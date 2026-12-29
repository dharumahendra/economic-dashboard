"""S-07 BI-Rate and S-09 JISDOR from bi.go.id.

Each statistic is one page that shows its newest ten rows. A daily run reads only that page; when
Silver is empty or ends before the oldest row shown, the missing span is fetched once through the
page's own "Unduh" (export) button. A gap of any length therefore heals itself, without a flag.

- `bi.policy_rate`: one observation per Board of Governors meeting (RDG), dated the decision day.
  It is an event series: a value holds until the next decision, so features must read it with an
  ASOF join (TEORI.md DB-3). BI's table starts in April 2016 with the BI 7-Day Reverse Repo Rate,
  which became the policy rate on 19 August 2016 (until then that was the 12-month BI Rate,
  6.75% in April 2016) and was renamed BI-Rate in December 2023.
- `fx.jisdor`: BI's reference USD/IDR rate, from interbank spot transactions, on business days.
  Kept apart from `fx.usd_idr` because the definition differs (decided 16 Dec 2026).

When a value became known: rows read after their own UTC day are dated the start of the next UTC
day and flagged as estimated (BI publishes both on the day itself, so this is slightly late, never
early). Rows read on their own day keep the exact fetch time.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urljoin, urlsplit

import openpyxl
import polars as pl

from i360_pipeline.sources import ParseError, day_start, incoming_frame, observation
from i360_pipeline.sources.aspnet import Page, clean

SOURCE = "bi"
PAUSE = 2.0  # seconds between two requests to bi.go.id
BASE = "https://www.bi.go.id"
PAGE_ROWS = 10  # rows a page shows

_PRESS_PATH = "/id/publikasi/ruang-media/news-release/"
_MONTHS = {
    name: number
    for number, name in enumerate(
        [
            "januari",
            "februari",
            "maret",
            "april",
            "mei",
            "juni",
            "juli",
            "agustus",
            "september",
            "oktober",
            "november",
            "desember",
        ],
        start=1,
    )
}
_LONG_DATE = re.compile(r"(\d{1,2}) ([A-Za-z]+) (\d{4})")
_US_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?: 12:00:00 AM)?")
_SUPPORT_ID = re.compile(rb"support ID is:\s*(?:<[^>]*>\s*)*(\d+)")
_NUMBER = re.compile(r"(?:Rp ?)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))? ?%?")


@dataclass(frozen=True)
class Table:
    series_id: str
    bronze: str
    url: str
    value_headers: tuple[str, ...]  # what the page and the export call the value column
    first_day: date


POLICY_RATE = Table(
    "bi.policy_rate",
    "bi_rate",
    f"{BASE}/id/statistik/indikator/bi-rate.aspx",
    ("BI-Rate", "BI-7Day-RR"),
    date(2016, 4, 21),
)
JISDOR = Table(
    "fx.jisdor",
    "bi_jisdor",
    f"{BASE}/id/statistik/informasi-kurs/jisdor/default.aspx",
    ("Kurs",),
    date(2013, 5, 20),
)


def check_access(payload: bytes) -> None:
    """bi.go.id's firewall answers a request it refuses with a normal-looking (HTTP 200) page."""
    if b"The requested URL was rejected" not in payload:
        return
    found = _SUPPORT_ID.search(payload)
    detail = f" (support id {found[1].decode()})" if found else ""
    raise ParseError(f"bi.go.id refused the request{detail}")


def parse_page(page: Page, table: Table, raw_ref: str, fetched_at: datetime) -> pl.DataFrame:
    """The newest rows, as shown on the statistic's page."""
    rows = page.table_with("Tanggal")
    if rows is None:
        raise ParseError(f"{table.bronze}: the page has no data table")
    return _frame([[c.text for c in row] for row in rows], table, raw_ref, fetched_at)


def parse_export(payload: bytes, table: Table, raw_ref: str, fetched_at: datetime) -> pl.DataFrame:
    """The spreadsheet behind the page's export button."""
    try:
        book = openpyxl.load_workbook(io.BytesIO(payload), read_only=True, data_only=True)
        sheet = [
            [clean(str(v)) if v is not None else "" for v in row]
            for row in book.worksheets[0].iter_rows(values_only=True)
        ]
    except (zipfile.BadZipFile, KeyError, ValueError, IndexError, OSError):
        # An expired or rejected form answers with an HTML page instead of a spreadsheet.
        raise ParseError(f"{table.bronze}: the export is not a spreadsheet") from None
    header = next((i for i, row in enumerate(sheet) if "Tanggal" in row), None)
    if header is None:
        raise ParseError(f"{table.bronze}: the export has no 'Tanggal' column")
    return _frame(sheet[header:], table, raw_ref, fetched_at)


def parse_press_links(page: Page) -> dict[date, str]:
    """Decision day -> press release URL, for the rows shown on the BI-Rate page."""
    rows = page.table_with("Tanggal")
    if rows is None:
        raise ParseError("bi_rate: the page has no data table")
    column = [c.text for c in rows[0]].index("Tanggal")
    links = {}
    for row in rows[1:]:
        href = next((c.href for c in row if c.href), None)
        if href:
            links[parse_day(row[column].text)] = press_url(href)
    return links


def press_url(href: str) -> str:
    """Absolute URL of a press release; anything that is not one on bi.go.id is refused."""
    url = urljoin(BASE, href)
    parts = urlsplit(url)
    if (parts.scheme, parts.netloc) != ("https", urlsplit(BASE).netloc) or not (
        parts.path.lower().startswith(_PRESS_PATH)
    ):
        raise ParseError("bi_rate: unexpected press release link")
    return url


def parse_day(text: str) -> date:
    """`16 Desember 2026` (pages, BI-Rate export) or `12/16/2026 12:00:00 AM` (JISDOR export)."""
    try:
        if m := _LONG_DATE.fullmatch(text):
            return date(int(m[3]), _MONTHS[m[2].lower()], int(m[1]))
        if m := _US_DATE.fullmatch(text):
            return date(int(m[3]), int(m[1]), int(m[2]))
    except (KeyError, ValueError):
        pass
    raise ParseError(f"bi: unexpected date {text!r}")


def parse_number(text: str) -> float:
    """`Rp 18.438,00` -> 18438.0, `6,25 %` -> 6.25."""
    m = _NUMBER.fullmatch(text)
    if m is None:
        raise ParseError(f"bi: unexpected number {text!r}")
    return float(f"{m[1].replace('.', '')}.{m[2] or 0}")


def known_from(day: date, fetched_at: datetime) -> datetime | None:
    """Estimated publication time, or None when the fetch time itself is the better answer."""
    estimate = day_start(day + timedelta(days=1))
    return estimate if estimate <= fetched_at else None


def newest_day(silver_latest: pl.DataFrame, table: Table) -> date | None:
    return max(days(silver_latest, table), default=None)


def days(silver_latest: pl.DataFrame, table: Table) -> list[date]:
    rows = silver_latest.filter(pl.col("series_id") == table.series_id)
    return sorted(rows.get_column("period_start").to_list())


def _frame(
    rows: Iterable[list[str]], table: Table, raw_ref: str, fetched_at: datetime
) -> pl.DataFrame:
    header, *body = rows
    value_column = next((header.index(h) for h in table.value_headers if h in header), None)
    if value_column is None:
        raise ParseError(f"{table.bronze}: no {' or '.join(table.value_headers)} column")
    day_column = header.index("Tanggal")

    observations, seen = [], []
    for row in body:
        if not any(row):
            continue
        if len(row) <= max(value_column, day_column):
            raise ParseError(f"{table.bronze}: a row has only {len(row)} columns")
        day = parse_day(row[day_column])
        known = known_from(day, fetched_at)
        seen.append(day)
        observations.append(
            observation(
                table.series_id,
                (day, day),
                parse_number(row[value_column]),
                source=SOURCE,
                raw_ref=raw_ref,
                known_from=known,
                estimated=known is not None,
            )
        )
    if not observations:
        raise ParseError(f"{table.bronze}: no rows")
    # Both layouts are sorted by day. Day and month read the wrong way round would break the order
    # (or give a day in the future), so this also guards the US-style dates of the JISDOR export.
    if seen != sorted(set(seen)) and seen != sorted(set(seen), reverse=True):
        raise ParseError(f"{table.bronze}: days are not in order")
    if max(seen) > fetched_at.astimezone(UTC).date() + timedelta(days=1):
        raise ParseError(f"{table.bronze}: {max(seen)} is in the future")
    return incoming_frame(observations)
