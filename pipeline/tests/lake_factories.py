"""Small builders for lake test data."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import polars as pl

from i360_pipeline.lake import INCOMING_SCHEMA, SILVER_SCHEMA

T0 = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
T1 = T0 + timedelta(days=30)
T2 = T0 + timedelta(days=60)

SERIES = "wb.cpi.yoy"
P2024 = date(2024, 1, 1)
P2025 = date(2025, 1, 1)


def row(
    value: float,
    *,
    series_id: str = SERIES,
    period_start: date = P2024,
    period_end: date | None = None,
    source: str = "worldbank",
    raw_ref: str = "bronze/worldbank/2026/01/01/r1.json",
    known_from: datetime | None = None,
    estimated: bool = False,
) -> dict[str, Any]:
    """One incoming observation."""
    return {
        "series_id": series_id,
        "period_start": period_start,
        "period_end": period_end or date(period_start.year, 12, 31),
        "value": value,
        "source": source,
        "raw_ref": raw_ref,
        "known_from": known_from,
        "known_from_estimated": estimated,
    }


def incoming(*rows: dict[str, Any]) -> pl.DataFrame:
    return pl.from_dicts(list(rows), schema=INCOMING_SCHEMA)


def version(
    value: float,
    known_from: datetime,
    known_until: datetime | None = None,
    *,
    series_id: str = SERIES,
    period_start: date = P2024,
    source: str = "worldbank",
    run_id: str = "r1",
) -> dict[str, Any]:
    """One Silver row, for building tables by hand."""
    return {
        "series_id": series_id,
        "period_start": period_start,
        "period_end": date(period_start.year, 12, 31),
        "value": value,
        "known_from": known_from,
        "known_until": known_until,
        "known_from_estimated": False,
        "source": source,
        "ingest_run_id": run_id,
        "raw_ref": f"bronze/{source}/x/{run_id}.json",
    }


def silver(*versions: dict[str, Any]) -> pl.DataFrame:
    return pl.from_dicts(list(versions), schema=SILVER_SCHEMA)
