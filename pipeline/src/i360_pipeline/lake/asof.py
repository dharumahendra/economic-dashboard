"""Point-in-time views of Silver (PLAN §6.3 query `as_of`; TEORI.md DB-3)."""

from __future__ import annotations

from datetime import datetime

import polars as pl

from i360_pipeline.lake.schema import require_utc, to_silver


def as_of(table: pl.DataFrame, t: datetime) -> pl.DataFrame:
    """Versions that were known at instant `t`: known_from <= t < known_until (half-open)."""
    require_utc(t, "t")
    return to_silver(table).filter(
        pl.col("known_from") <= t,
        pl.col("known_until").is_null() | (pl.col("known_until") > t),
    )


def latest(table: pl.DataFrame) -> pl.DataFrame:
    """The current version of every key (known_until IS NULL)."""
    return to_silver(table).filter(pl.col("known_until").is_null())
