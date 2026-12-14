"""S-02/S-03 USD/IDR as one series `fx.usd_idr` (decided 14 Dec 2026).

- ExchangeRate-API gives the daily value. Its free plan updates once a day at about 00:00 UTC; the
  observation is dated the UTC day of that update.
- Frankfurter (ECB reference rates) only fills days the pipeline missed: weekdays after the last
  known day before today. Days already in Silver are never requested again, and a day Frankfurter
  has no rate for (an ECB holiday) is not retried once a later day is known.
- The history already collected in Neon becomes the lake's history (see `parse_neon_legacy`).

The ExchangeRate-API key is part of the URL, so `latest_url` must never be logged.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import polars as pl

from i360_pipeline.sources import ParseError, day_start, incoming_frame, load_json, observation

SERIES_ID = "fx.usd_idr"
ERAPI_SOURCE = "exchangerate_api"
FRANKFURTER_SOURCE = "frankfurter"
NEON_LEGACY_BRONZE = "neon_legacy"  # Bronze name for the one-time export of the old Neon table

# Strings the TypeScript ingest wrote to `ExchangeRate.source`.
_LEGACY_SOURCES = {
    "Frankfurter (Bulk History)": FRANKFURTER_SOURCE,
    "Exchange Rate API": ERAPI_SOURCE,
    "Exchangerate API": ERAPI_SOURCE,
}


def latest_url(api_key: str) -> str:
    return f"https://v6.exchangerate-api.com/v6/{api_key}/latest/USD"


def frankfurter_url(start: date, end: date) -> str:
    return f"https://api.frankfurter.dev/v1/{start:%Y-%m-%d}..{end:%Y-%m-%d}?base=USD&symbols=IDR"


def parse_latest(payload: bytes, raw_ref: str) -> pl.DataFrame:
    doc = load_json(payload, "exchangerate-api")
    if not isinstance(doc, dict):
        raise ParseError("exchangerate-api: unexpected shape")
    if doc.get("result") != "success":
        raise ParseError(f"exchangerate-api: {doc.get('error-type', 'unknown error')}")
    if doc.get("base_code") != "USD":
        raise ParseError("exchangerate-api: base is not USD")
    try:
        rate = float(doc["conversion_rates"]["IDR"])
        updated = datetime.fromtimestamp(int(doc["time_last_update_unix"]), tz=UTC)
    except (KeyError, TypeError, ValueError):
        raise ParseError("exchangerate-api: missing IDR rate or update time") from None
    day = updated.date()
    return incoming_frame(
        [observation(SERIES_ID, (day, day), rate, source=ERAPI_SOURCE, raw_ref=raw_ref)]
    )


def parse_frankfurter(payload: bytes, raw_ref: str, *, only: Iterable[date]) -> pl.DataFrame:
    """Rates for the days in `only`; any other day in the response is ignored."""
    doc = load_json(payload, "frankfurter")
    if not isinstance(doc, dict) or doc.get("base") != "USD" or "rates" not in doc:
        raise ParseError("frankfurter: unexpected shape")
    wanted = set(only)
    rows = []
    for key, rates in sorted(doc["rates"].items()):
        try:
            day = date.fromisoformat(key)
            rate = float(rates["IDR"])
        except (KeyError, TypeError, ValueError):
            raise ParseError(f"frankfurter: bad entry for {key!r}") from None
        if day in wanted:
            rows.append(
                observation(SERIES_ID, (day, day), rate, source=FRANKFURTER_SOURCE, raw_ref=raw_ref)
            )
    return incoming_frame(rows)


def gap_days(known: Iterable[date], today: date) -> list[date]:
    """Weekdays strictly between the last known day before `today` and `today`.

    Empty when nothing is known yet: the history comes from the backfill, not from gap filling.
    """
    before = [d for d in known if d < today]
    if not before:
        return []
    day, missing = max(before) + timedelta(days=1), []
    while day < today:
        if day.weekday() < 5:
            missing.append(day)
        day += timedelta(days=1)
    return missing


def known_days(silver_latest: pl.DataFrame) -> set[date]:
    rows = silver_latest.filter(pl.col("series_id") == SERIES_ID)
    return set(rows.get_column("period_start").to_list())


def neon_legacy_payload(rows: Iterable[tuple[datetime, float, str | None]]) -> bytes:
    """Serialize `ExchangeRate` rows (date, rate, source) read from Neon, for Bronze."""
    records = [
        {"date": d.replace(tzinfo=UTC).isoformat(), "rate": r, "source": s}
        for d, r, s in sorted(rows, key=lambda x: (x[0], x[2] or ""))
    ]
    return json.dumps({"table": "ExchangeRate", "currency": "USD", "rows": records}).encode()


def parse_neon_legacy(payload: bytes, raw_ref: str) -> pl.DataFrame:
    """The old Neon history as backfill rows.

    One value per UTC day; when a day has several rows, ExchangeRate-API wins (it is the primary
    source), then the latest timestamp. `known_from`:
    - ExchangeRate-API rows: the stored timestamp, which is when the TypeScript cron fetched the
      rate, so it is exact;
    - Frankfurter rows: the start of the next UTC day, flagged as estimated. ECB publishes around
      16:00 CET on the day, so this is slightly late, never early (no look-ahead in training).
    """
    doc = load_json(payload, "neon legacy")
    try:
        records = [
            (datetime.fromisoformat(r["date"]), float(r["rate"]), _legacy_source(r["source"]))
            for r in doc["rows"]
        ]
    except ParseError:
        raise
    except (KeyError, TypeError, ValueError):
        raise ParseError("neon legacy: unexpected shape") from None

    chosen: dict[date, tuple[datetime, float, str]] = {}
    for stamp, rate, source in records:
        day = stamp.astimezone(UTC).date()
        current = chosen.get(day)
        if current is None or _rank(source, stamp) > _rank(current[2], current[0]):
            chosen[day] = (stamp, rate, source)

    rows = []
    for day, (stamp, rate, source) in sorted(chosen.items()):
        exact = source == ERAPI_SOURCE
        known = stamp.astimezone(UTC) if exact else day_start(day + timedelta(days=1))
        rows.append(
            observation(
                SERIES_ID,
                (day, day),
                rate,
                source=source,
                raw_ref=raw_ref,
                known_from=known,
                estimated=not exact,
            )
        )
    return incoming_frame(rows)


def _legacy_source(value: Any) -> str:
    if value not in _LEGACY_SOURCES:
        raise ParseError(f"neon legacy: unknown source {value!r}")
    return _LEGACY_SOURCES[value]


def _rank(source: str, stamp: datetime) -> tuple[bool, datetime]:
    return source == ERAPI_SOURCE, stamp
