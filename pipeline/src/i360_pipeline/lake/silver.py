"""Silver storage: one Parquet file per source (PLAN §6.2; TEORI.md DB-2, DB-8).

`YEARLY_SOURCES` have one file per source and year (`source=pihps/year=2026/data.parquet`) and are
read and written with `read_silver_year` / `write_silver_year`; `read_silver` leaves them out. Every
version of a key has the same `period_start`, so a key never spans two of these files.

A write is validated before anything is replaced: the new table must satisfy the bitemporal
invariants and must only append to (or close versions of) what is on disk. Files are written to
temporary names first and swapped in afterwards. Across several partitions this is not one atomic
step locally; the lake's commit to the Hugging Face dataset is the transaction boundary (DB-2).
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path

import polars as pl

from i360_pipeline.lake.invariants import Violation, check_append_only, check_invariants
from i360_pipeline.lake.schema import (
    SAFE_SEGMENT,
    SORT_ORDER,
    YEARLY_SOURCES,
    empty_silver,
    to_silver,
)

SILVER_OBSERVATIONS = Path("silver", "observations")
PARTITION_FILE = "data.parquet"


class SilverWriteError(ValueError):
    def __init__(self, violations: list[Violation]):
        self.violations = violations
        preview = "; ".join(
            f"{v.rule} {v.series_id}@{v.period_start}: {v.detail}" for v in violations[:5]
        )
        more = f" (+{len(violations) - 5} more)" if len(violations) > 5 else ""
        super().__init__(f"refusing to write Silver: {preview}{more}")


def partition_path(root: Path, source: str) -> Path:
    if not SAFE_SEGMENT.fullmatch(source):
        raise ValueError(f"unsafe source for a path segment: {source!r}")
    return root / SILVER_OBSERVATIONS / f"source={source}" / PARTITION_FILE


def read_silver(root: Path) -> pl.DataFrame:
    files = sorted((root / SILVER_OBSERVATIONS).glob(f"source=*/{PARTITION_FILE}"))
    if not files:
        return empty_silver()
    return to_silver(pl.concat([pl.read_parquet(f) for f in files])).sort(SORT_ORDER)


def write_silver(root: Path, table: pl.DataFrame) -> list[Path]:
    """Validate and store a Silver table. Returns the partition files that changed."""
    table = to_silver(table).sort(SORT_ORDER)
    yearly = YEARLY_SOURCES & set(table.get_column("source").unique())
    if yearly:
        raise ValueError(f"{sorted(yearly)} must be written with write_silver_year")
    old = read_silver(root)
    _validate(old, table)

    staged: list[tuple[Path, Path]] = []
    for (source,), part in table.group_by("source", maintain_order=True):
        final = partition_path(root, str(source))
        previous = old.filter(pl.col("source") == source)
        if final.exists() and previous.equals(part):
            continue
        final.parent.mkdir(parents=True, exist_ok=True)
        tmp = final.with_name(f"{PARTITION_FILE}.tmp")
        part.write_parquet(tmp, statistics=True)
        staged.append((tmp, final))

    for tmp, final in staged:
        os.replace(tmp, final)
    return [final for _, final in staged]


def silver_years(root: Path, source: str) -> list[int]:
    """Years stored for a yearly source."""
    folder = partition_path(root, source).parent
    return sorted(int(p.parent.name[5:]) for p in folder.glob(f"year=*/{PARTITION_FILE}"))


def year_path(root: Path, source: str, year: int) -> Path:
    if source not in YEARLY_SOURCES:
        raise ValueError(f"{source!r} is not stored by year")
    return partition_path(root, source).parent / f"year={year}" / PARTITION_FILE


def read_silver_year(root: Path, source: str, year: int) -> pl.DataFrame:
    path = year_path(root, source, year)
    return to_silver(pl.read_parquet(path)) if path.exists() else empty_silver()


def scan_silver_years(root: Path, source: str, years: Iterable[int] | None = None) -> pl.LazyFrame:
    """Lazy view of a yearly source, so a query only loads the columns and rows it needs."""
    stored = silver_years(root, source)
    wanted = stored if years is None else sorted(set(years) & set(stored))
    if not wanted:
        return empty_silver().lazy()
    return pl.scan_parquet([year_path(root, source, y) for y in wanted])


def write_silver_year(root: Path, source: str, year: int, table: pl.DataFrame) -> bool:
    """Validate and store one year of a yearly source. Returns whether the file changed."""
    table = to_silver(table).sort(SORT_ORDER)
    foreign = table.filter(
        (pl.col("source") != source) | (pl.col("period_start").dt.year() != year)
    ).height
    if foreign:
        raise ValueError(f"{foreign} rows do not belong to {source} {year}")
    old = read_silver_year(root, source, year)
    if old.equals(table):
        return False
    _validate(old, table)
    final = year_path(root, source, year)
    final.parent.mkdir(parents=True, exist_ok=True)
    tmp = final.with_name(f"{PARTITION_FILE}.tmp")
    table.write_parquet(tmp, statistics=True)
    os.replace(tmp, final)
    return True


def _validate(old: pl.DataFrame, new: pl.DataFrame) -> None:
    violations = check_invariants(new) + check_append_only(old, new)
    if violations:
        raise SilverWriteError(violations)
