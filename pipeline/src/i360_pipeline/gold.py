"""Silver -> Gold with dbt (PLAN §6.2; TEORI.md DB-5, DE-1).

The dbt project in `pipeline/dbt` turns Silver files into the marts the website needs, as Parquet
files in `<lake>/gold`, and tests them. Gold holds nothing of its own: it is rebuilt from Silver on
every run and therefore not pushed to the dataset.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import polars as pl

from i360_pipeline.lake.silver import PARTITION_FILE, SILVER_OBSERVATIONS

PROJECT = Path(__file__).parents[2] / "dbt"
MARTS = ("series", "observation", "observation_revision", "food_price_weekly", "food_price_daily")


class GoldError(RuntimeError):
    """A dbt model or test failed."""


def build_gold(root: Path) -> dict[str, int]:
    """Build and test every mart. Returns the number of rows per mart."""
    from dbt.cli.main import dbtRunner

    root = root.resolve()
    gold = root / "gold"
    gold.mkdir(parents=True, exist_ok=True)
    silver = root / SILVER_OBSERVATIONS
    variables = {
        "observation_files": _posix(silver.glob(f"source=*/{PARTITION_FILE}")),
        "food_price_files": _posix(silver.glob(f"source=pihps/year=*/{PARTITION_FILE}")),
        "series_file": (root / "silver" / "series" / "data.parquet").as_posix(),
        "gold_dir": gold.as_posix(),
    }
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        options = {
            "--project-dir": str(PROJECT),
            "--profiles-dir": str(PROJECT),
            "--target-path": f"{work}/target",
            "--log-path": f"{work}/logs",
        }
        args = ["--quiet", "build", "--no-use-colors", *(a for o in options.items() for a in o)]
        result = dbtRunner().invoke(args, vars=variables)
    if not result.success:
        raise GoldError(_failures(result))
    return {name: _rows(gold / f"{name}.parquet") for name in MARTS}


def read_mart(root: Path, name: str) -> pl.DataFrame:
    return pl.read_parquet(root / "gold" / f"{name}.parquet")


def _posix(paths) -> list[str]:
    return sorted(p.as_posix() for p in paths)


def _rows(path: Path) -> int:
    return pl.scan_parquet(path).select(pl.len()).collect().item()


def _failures(result) -> str:
    if result.exception is not None:
        return f"dbt: {result.exception}"[:500]
    failed = [
        f"{r.node.name}: {(r.message or r.status)!s}"
        for r in getattr(result.result, "results", [])
        if str(r.status) in ("error", "fail")
    ]
    return ("dbt: " + "; ".join(failed))[:500]
