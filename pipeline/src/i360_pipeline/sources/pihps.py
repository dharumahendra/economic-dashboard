"""S-06 PIHPS: daily food prices in traditional markets, from Bank Indonesia.

One request returns one commodity for a span of days: the country, the provinces and their cities,
with one column per day (`dd/mm/yyyy`). The answer does not name the commodity, so a run first
reads BI's reference list and checks that every id still means what the catalog says.

- **Recent window.** BI keeps correcting prices for about two weeks (up to 15 days in the archive
  of v0rein/harga-pangan), so every run reads the last 30 days again. The merge turns a changed
  price into a new version and leaves the rest alone (TEORI.md DE-2).
- **History.** Each run also adds the 12 months before the oldest stored day, until 2018 is
  reached. BI needs about 3 seconds per commodity and month, so a span is fetched in quarters.

When a price became known: the fetch time, except for history, which is dated 14 days after the
price's day and flagged as estimated. In that archive 99% of prices appeared within 13 days.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlencode

import polars as pl

from i360_pipeline.catalog import PIHPS_COMMODITIES, pihps_series_id
from i360_pipeline.lake.schema import INCOMING_SCHEMA, UTC_TS
from i360_pipeline.regions import NATIONAL, pihps_regions
from i360_pipeline.sources import ParseError, load_json

SOURCE = "pihps"
PAUSE = 2.0  # seconds between two requests to bi.go.id
TIMEOUT = 120.0
FIRST_DAY = date(2018, 1, 1)
RECENT_DAYS = 30
HISTORY_MONTHS_PER_RUN = 12
CHUNK_MONTHS = 3
KNOWN_AFTER = timedelta(days=14)
NATIONAL_NAME = "Semua Provinsi"

_BASE = "https://www.bi.go.id/hargapangan/WebSite/TabelHarga/"
_TRADITIONAL_MARKET = 1
_ROW_KEYS = {"no", "name", "level"}
_DAY = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
_PRICE = re.compile(r"\d{1,3}(?:,\d{3})*|\d+")


@dataclass(frozen=True)
class Span:
    start: date
    end: date


def reference_url() -> str:
    query = urlencode({"price_type_id": _TRADITIONAL_MARKET})
    return f"{_BASE}GetRefCommodityAndCategory?{query}"


def grid_url(commodity: str, span: Span) -> str:
    query = {
        "price_type_id": _TRADITIONAL_MARKET,
        "comcat_id": commodity,
        "province_id": "",
        "showKota": "true",
        "showPasar": "false",
        "tipe_laporan": 1,  # daily
        "start_date": span.start.isoformat(),
        "end_date": span.end.isoformat(),
    }
    return f"{_BASE}GetGridDataKomoditas?{urlencode(query)}"


def recent_spans(newest: date | None, today: date) -> list[Span]:
    """The last 30 days, or everything since the newest stored day if that is longer ago."""
    start = today - timedelta(days=RECENT_DAYS)
    return list(_chunks(min(start, newest) if newest else start, today))


def history_spans(oldest: date) -> list[Span]:
    """Quarters before the oldest stored day, newest first; empty once 2018 is reached.

    The first days of 2018 may have no price at all, so the last week before `FIRST_DAY` counts as
    reached. Newest first keeps the stored history free of holes if a later quarter fails.
    """
    if oldest <= FIRST_DAY + timedelta(days=7):
        return []
    start = max(_months_before(oldest, HISTORY_MONTHS_PER_RUN), FIRST_DAY)
    return list(reversed(list(_chunks(start, oldest - timedelta(days=1)))))


def _chunks(start: date, end: date) -> Iterator[Span]:
    while start <= end:
        following = _months_before(start, -CHUNK_MONTHS)
        yield Span(start, min(end, following - timedelta(days=1)))
        start = following


def _months_before(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 - months
    return date(index // 12, index % 12 + 1, min(day.day, 28))


def check_reference(payload: bytes) -> None:
    """Every commodity id must still have the name the catalog knows it by."""
    doc = load_json(payload, "pihps reference")
    try:
        names = {str(r["id"]): (str(r["name"]).strip(), r["denomination"]) for r in doc["data"]}
    except (KeyError, TypeError):
        raise ParseError("pihps reference: unexpected shape") from None
    for commodity, spec in PIHPS_COMMODITIES.items():
        if names.get(commodity) != (spec.name, "kg"):
            raise ParseError(f"pihps: {commodity} is now {names.get(commodity)}, not {spec.name!r}")


def parse_grid(
    payload: bytes, commodity: str, span: Span, raw_ref: str, fetched_at: datetime, *, history: bool
) -> tuple[pl.DataFrame, set[str]]:
    """Prices as incoming rows, plus the names of places with prices that have no known code."""
    doc = load_json(payload, "pihps")
    grid = doc.get("data") if isinstance(doc, dict) else None
    if not isinstance(grid, list) or not grid:
        raise ParseError(f"pihps {commodity}: no data list")

    days = {key: _day(key, commodity, span) for row in grid for key in _day_keys(row, commodity)}
    regions: list[str] = []
    periods: list[date] = []
    prices: list[float] = []
    unknown: set[str] = set()
    province = ""
    for row in grid:
        name, level = str(row["name"]).strip(), row["level"]
        if level < 2:
            province = name
        code = pihps_regions().get((province, name if level == 2 else ""))
        if (level == 0) != (code == NATIONAL):
            raise ParseError(f"pihps {commodity}: unexpected national row {name!r}")
        for key, day in days.items():
            text = row.get(key)
            if text in (None, "", "-"):
                continue  # not reported, not zero
            price = _price(text, commodity)
            if code is None:
                unknown.add(f"{province}/{name}")
                continue
            regions.append(code)
            periods.append(day)
            prices.append(price)

    frame = pl.DataFrame(
        {"region": regions, "period_start": periods, "value": prices},
        schema={"region": pl.String, "period_start": pl.Date, "value": pl.Float64},
    )
    known = (
        (pl.col("period_start") + KNOWN_AFTER).cast(pl.Datetime("us")).dt.replace_time_zone("UTC")
        if history
        else pl.lit(None, dtype=UTC_TS)
    )
    rows = (
        frame.with_columns(
            series_id=pl.lit(pihps_series_id(commodity, "")) + pl.col("region"),
            period_end=pl.col("period_start"),
            source=pl.lit(SOURCE),
            raw_ref=pl.lit(raw_ref),
            estimate=known,
        )
        .with_columns(
            # A price really fetched before its estimate keeps the fetch time.
            known_from=pl.when(pl.col("estimate") <= fetched_at.astimezone(UTC)).then("estimate")
        )
        .with_columns(known_from_estimated=pl.col("known_from").is_not_null())
        .select(INCOMING_SCHEMA.names())
        .cast(dict(INCOMING_SCHEMA))
    )
    return rows, unknown


def _day_keys(row: object, commodity: str) -> list[str]:
    if not isinstance(row, dict) or not row.keys() >= _ROW_KEYS or row["level"] not in (0, 1, 2):
        raise ParseError(f"pihps {commodity}: unexpected row")
    return [key for key in row if key not in _ROW_KEYS]


def _day(key: str, commodity: str, span: Span) -> date:
    match = _DAY.fullmatch(key)
    try:
        day = date(int(match[3]), int(match[2]), int(match[1])) if match else None
    except ValueError:
        day = None
    # A day outside the request would mean that day and month are the other way round.
    if day is None or not span.start <= day <= span.end:
        raise ParseError(f"pihps {commodity}: unexpected column {key!r}")
    return day


def _price(text: object, commodity: str) -> float:
    if not isinstance(text, str) or not _PRICE.fullmatch(text.strip()):
        raise ParseError(f"pihps {commodity}: unexpected price {text!r}")
    return float(text.replace(",", ""))
