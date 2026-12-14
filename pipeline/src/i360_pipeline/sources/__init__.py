"""Source adapters. Each module builds request URLs and parses a stored response (bytes) into
incoming Silver rows. Parsers are pure functions over Bronze payloads, so Silver can be rebuilt
from Bronze and every parser is tested on recorded responses."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime
from typing import Any

import polars as pl

from i360_pipeline.lake.schema import INCOMING_SCHEMA


class ParseError(ValueError):
    """A response does not have the shape the parser expects (a contract break at the source)."""


def annual(year: int) -> tuple[date, date]:
    return date(year, 1, 1), date(year, 12, 31)


def day_start(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def load_json(payload: bytes, what: str) -> Any:
    try:
        return json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ParseError(f"{what}: not JSON ({type(error).__name__})") from None


def incoming_frame(rows: Iterable[Mapping[str, Any]]) -> pl.DataFrame:
    """Rows -> a frame in the incoming layout. Missing optional columns get their defaults."""
    rows = list(rows)
    if not rows:
        return pl.DataFrame(schema=INCOMING_SCHEMA)
    frame = pl.from_dicts(rows, schema=INCOMING_SCHEMA)
    return frame.with_columns(pl.col("known_from_estimated").fill_null(False))


def observation(
    series_id: str,
    period: tuple[date, date],
    value: float,
    *,
    source: str,
    raw_ref: str,
    known_from: datetime | None = None,
    estimated: bool = False,
) -> dict[str, Any]:
    return {
        "series_id": series_id,
        "period_start": period[0],
        "period_end": period[1],
        "value": float(value),
        "source": source,
        "raw_ref": raw_ref,
        "known_from": known_from,
        "known_from_estimated": estimated,
    }
