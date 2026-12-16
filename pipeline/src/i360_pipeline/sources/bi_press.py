"""S-08 press releases of BI's policy meetings (RDG), the training text for Hawk-o-meter (SP-6).

One row per decision in `silver/press_releases/data.parquet`, linked from the BI-Rate table. The
text is © Bank Indonesia: it stays in the private lake, and the site may only show scores, short
quotes and a link to BI (decided 16 Dec 2026). Never commit a real release as a test fixture.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import polars as pl

from i360_pipeline.lake.append_only import read_table, write_table
from i360_pipeline.lake.schema import UTC_TS
from i360_pipeline.sources import ParseError
from i360_pipeline.sources.aspnet import Page
from i360_pipeline.sources.bi import PAGE_ROWS, known_from

BRONZE = "bi_press"
PRESS_FILE = Path("silver", "press_releases", "data.parquet")
MAX_PER_RUN = 40  # the history (131 decisions) arrives over a few runs instead of in one burst
MIN_BODY = 500  # characters; the shortest real release is several thousand

PRESS_SCHEMA = pl.Schema(
    {
        "decision_date": pl.Date,
        "url": pl.String,
        "number": pl.String,  # e.g. 28/271/DKom
        "title": pl.String,
        "body": pl.String,  # one line per paragraph
        "known_from": UTC_TS,
        "known_from_estimated": pl.Boolean,
        "fetched_at": UTC_TS,
        "raw_ref": pl.String,
    }
)

_NUMBER = re.compile(r"No\s*\.?\s*(\d+\s*/\s*\d+\s*/\s*DKom)", re.IGNORECASE)


def parse_release(
    payload: bytes, *, decision_date: date, url: str, raw_ref: str, fetched_at: datetime
) -> pl.DataFrame:
    page = Page(payload)
    body = page.field_text("Page Content")
    if body is None:
        raise ParseError("bi_press: the page has no content field")
    if len(body) < MIN_BODY:
        raise ParseError(f"bi_press: the text is only {len(body)} characters")
    if not page.title:
        raise ParseError("bi_press: the page has no title")
    number = _NUMBER.search(body[:200])
    known = known_from(decision_date, fetched_at)
    row = {
        "decision_date": decision_date,
        "url": url,
        "number": re.sub(r"\s+", "", number[1]) if number else None,
        "title": page.title,
        "body": body,
        "known_from": known or fetched_at.astimezone(UTC),
        "known_from_estimated": known is not None,
        "fetched_at": fetched_at.astimezone(UTC),
        "raw_ref": raw_ref,
    }
    return pl.from_dicts([row], schema=PRESS_SCHEMA)


def missing_releases(decisions: list[date], table: pl.DataFrame) -> list[date]:
    """Decisions whose text is not stored yet, newest first."""
    stored = set(table.get_column("decision_date").to_list())
    return sorted(set(decisions) - stored, reverse=True)


def search_window(decisions: list[date], day: date) -> tuple[date, date]:
    """A date range around `day` that the BI-Rate page can show without paging."""
    ordered = sorted(decisions)
    start = ordered.index(day) // PAGE_ROWS * PAGE_ROWS
    block = ordered[start : start + PAGE_ROWS]
    return block[0] - timedelta(days=1), block[-1] + timedelta(days=1)


def read_press(root: Path) -> pl.DataFrame:
    return read_table(root / PRESS_FILE, PRESS_SCHEMA)


def write_press(root: Path, table: pl.DataFrame) -> bool:
    ordered = table.sort("decision_date")
    return write_table(root / PRESS_FILE, PRESS_SCHEMA, ordered, "press releases")
