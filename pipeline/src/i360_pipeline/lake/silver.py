"""Silver storage: one Parquet file per source (PLAN §6.2; TEORI.md DB-2, DB-8).

A write is validated before anything is replaced: the new table must satisfy the bitemporal
invariants and must only append to (or close versions of) what is on disk. Files are written to
temporary names first and swapped in afterwards. Across several partitions this is not one atomic
step locally; the lake's commit to the Hugging Face dataset is the transaction boundary (DB-2).
"""

from __future__ import annotations

import os
from pathlib import Path

import polars as pl

from i360_pipeline.lake.invariants import Violation, check_append_only, check_invariants
from i360_pipeline.lake.schema import SAFE_SEGMENT, SORT_ORDER, empty_silver, to_silver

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
    old = read_silver(root)
    violations = check_invariants(table) + check_append_only(old, table)
    if violations:
        raise SilverWriteError(violations)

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
