"""Column layout of the Silver `observations` table (docs/PLAN.md §6.3)."""

from __future__ import annotations

import re
from datetime import datetime

import polars as pl

UTC_TS = pl.Datetime(time_unit="us", time_zone="UTC")

# Silver observations: one row per version of a value. Field order is the on-disk order.
SILVER_SCHEMA = pl.Schema(
    {
        "series_id": pl.String,
        "period_start": pl.Date,
        "period_end": pl.Date,
        "value": pl.Float64,
        "known_from": UTC_TS,
        "known_until": UTC_TS,
        "known_from_estimated": pl.Boolean,
        "source": pl.String,
        "ingest_run_id": pl.String,
        "raw_ref": pl.String,
    }
)

# What a source parser hands to the merge. `known_from` is optional: leave it null and the merge
# uses the run time; set it (with `known_from_estimated=True`) only for historical backfill.
INCOMING_SCHEMA = pl.Schema(
    {
        "series_id": pl.String,
        "period_start": pl.Date,
        "period_end": pl.Date,
        "value": pl.Float64,
        "source": pl.String,
        "raw_ref": pl.String,
        "known_from": UTC_TS,
        "known_from_estimated": pl.Boolean,
    }
)

INCOMING_REQUIRED = ("series_id", "period_start", "period_end", "value", "source", "raw_ref")

KEY = ("series_id", "period_start")
SORT_ORDER = ("series_id", "period_start", "known_from")

MANUAL_SOURCE = "manual"

# Sources with millions of rows. Their Silver partition is split by the year of `period_start`, so a
# daily run rewrites one small file instead of the whole history, and they are read on their own.
YEARLY_SOURCES = frozenset({"pihps"})

# Allowed characters for names used as path segments (source, run_id).
SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def empty_silver() -> pl.DataFrame:
    return pl.DataFrame(schema=SILVER_SCHEMA)


def to_silver(df: pl.DataFrame) -> pl.DataFrame:
    """Select and cast columns to the Silver layout. Fails if a column is missing."""
    missing = [c for c in SILVER_SCHEMA.names() if c not in df.columns]
    if missing:
        raise ValueError(f"missing Silver columns: {missing}")
    return df.select(SILVER_SCHEMA.names()).cast(dict(SILVER_SCHEMA))


def to_incoming(df: pl.DataFrame) -> pl.DataFrame:
    """Fill optional columns, cast to the incoming layout and reject nulls in required columns."""
    missing = [c for c in INCOMING_REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"missing incoming columns: {missing}")
    if "known_from" not in df.columns:
        df = df.with_columns(pl.lit(None, dtype=UTC_TS).alias("known_from"))
    if "known_from_estimated" not in df.columns:
        df = df.with_columns(pl.lit(False).alias("known_from_estimated"))
    df = df.select(INCOMING_SCHEMA.names()).cast(dict(INCOMING_SCHEMA))

    nulls = {c: n for c in INCOMING_REQUIRED if (n := df.get_column(c).null_count())}
    if nulls:
        raise ValueError(f"null values in required columns: {nulls}")
    if df.get_column("value").is_nan().any():
        raise ValueError("NaN in column 'value'")
    if df.get_column("known_from_estimated").null_count():
        raise ValueError("null values in column 'known_from_estimated'")
    estimated_without_time = df.filter(
        pl.col("known_from_estimated") & pl.col("known_from").is_null()
    ).height
    if estimated_without_time:
        raise ValueError("known_from_estimated=True requires known_from")
    return df


def require_utc(ts: datetime, name: str) -> datetime:
    """Reject naive timestamps so every time in the lake is an unambiguous UTC instant."""
    if ts.tzinfo is None or ts.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware (UTC)")
    return ts
