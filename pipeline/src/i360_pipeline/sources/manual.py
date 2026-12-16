"""S-11 manual values from `manual_overrides.yaml`: provisional numbers before an official release.

Each entry must name its publisher, source document and release date (decided 14 Dec 2026). The
release date becomes `known_from` (flagged estimated: only the day is known). The merge closes a
manual value as soon as the official source delivers the same period and never lets a manual value
replace an official one (PLAN §6.3 rule 5).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import polars as pl
import yaml

from i360_pipeline.catalog import BY_ID
from i360_pipeline.lake.schema import MANUAL_SOURCE
from i360_pipeline.sources import ParseError, annual, day_start, incoming_frame, observation

SOURCE = MANUAL_SOURCE
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "manual_overrides.yaml"
REQUIRED = ("series_id", "period", "value", "publisher", "document", "released")


def parse_overrides(payload: bytes, raw_ref: str, *, today: date) -> pl.DataFrame:
    try:
        doc = yaml.safe_load(payload) or {}
    except yaml.YAMLError as error:
        raise ParseError(f"manual overrides: invalid YAML ({type(error).__name__})") from None
    entries = doc.get("overrides") if isinstance(doc, dict) else None
    if entries is None:
        entries = []
    if not isinstance(entries, list):
        raise ParseError("manual overrides: `overrides` must be a list")

    rows = [_row(i, entry, raw_ref, today) for i, entry in enumerate(entries)]
    keys = [(r["series_id"], r["period_start"]) for r in rows]
    if len(keys) != len(set(keys)):
        raise ParseError("manual overrides: the same series and period appear twice")
    return incoming_frame(rows)


def _row(index: int, entry: Any, raw_ref: str, today: date) -> dict[str, Any]:
    where = f"manual overrides entry {index}"
    if not isinstance(entry, dict):
        raise ParseError(f"{where}: not a mapping")
    missing = [k for k in REQUIRED if entry.get(k) in (None, "")]
    if missing:
        raise ParseError(f"{where}: missing {missing}")
    series = BY_ID.get(entry["series_id"])
    if series is None or MANUAL_SOURCE not in series.sources:
        raise ParseError(f"{where}: series {entry['series_id']!r} does not accept manual values")

    released = entry["released"]
    if not isinstance(released, date) or released > today:
        raise ParseError(f"{where}: `released` must be a date not after today")
    period = entry["period"]
    if series.frequency == "annual" and isinstance(period, int):
        span = annual(period)
    elif series.frequency == "daily" and isinstance(period, date):
        span = (period, period)
    else:
        raise ParseError(f"{where}: `period` does not match a {series.frequency} series")
    if isinstance(entry["value"], bool) or not isinstance(entry["value"], int | float):
        raise ParseError(f"{where}: `value` must be a number")

    return observation(
        series.series_id,
        span,
        entry["value"],
        source=SOURCE,
        raw_ref=raw_ref,
        known_from=day_start(released),
        estimated=True,
    )
