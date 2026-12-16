"""S-10 news archive: Google News RSS headlines per topic.

The feed only keeps a short window, so the raw XML of every fetch is stored in Bronze and the
headlines are appended to `silver/news/data.parquet`, one row per (topic, guid), keeping the first
time each headline was seen. Headlines are never rewritten or deleted.

The feed's terms allow personal, non-commercial use; the project uses it on that basis (decided
14 Dec 2026).
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote

import polars as pl

from i360_pipeline.lake.schema import UTC_TS
from i360_pipeline.sources import ParseError

SOURCE = "google_news"
NEWS_FILE = Path("silver", "news", "data.parquet")

# Same queries as web/services/news/news-service.ts.
TOPICS = {
    "inflation": "Inflasi Indonesia",
    "gdp": "Pertumbuhan ekonomi Indonesia",
    "exchange": "Kurs Rupiah Dollar BI",
    "unemployment": "Pengangguran Indonesia",
}

NEWS_SCHEMA = pl.Schema(
    {
        "topic": pl.String,
        "guid": pl.String,
        "title": pl.String,
        "publisher": pl.String,
        "link": pl.String,
        "published_at": UTC_TS,
        "first_seen_at": UTC_TS,
        "raw_ref": pl.String,
    }
)
NEWS_KEY = ("topic", "guid")


def feed_url(query: str) -> str:
    return f"https://news.google.com/rss/search?q={quote(query)}+when:7d&hl=id-ID&gl=ID&ceid=ID:id"


def parse_feed(payload: bytes, *, topic: str, raw_ref: str, fetched_at: datetime) -> pl.DataFrame:
    head = payload[:2048].upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        raise ParseError("google news: DTDs are not accepted")
    try:
        channel = ET.fromstring(payload).find("channel")
    except ET.ParseError:
        raise ParseError("google news: not XML") from None
    if channel is None:
        raise ParseError("google news: no channel")

    rows, seen = [], set()
    for item in channel.findall("item"):
        guid = (item.findtext("guid") or "").strip()
        title = (item.findtext("title") or "").strip()
        if not guid or not title or guid in seen:
            continue
        seen.add(guid)
        publisher = (item.findtext("source") or "").strip()
        rows.append(
            {
                "topic": topic,
                "guid": guid,
                "title": _strip_publisher(title, publisher),
                "publisher": publisher or None,
                "link": (item.findtext("link") or "").strip() or None,
                "published_at": _published(item.findtext("pubDate")),
                "first_seen_at": fetched_at.astimezone(UTC),
                "raw_ref": raw_ref,
            }
        )
    if not rows:
        return pl.DataFrame(schema=NEWS_SCHEMA)
    return pl.from_dicts(rows, schema=NEWS_SCHEMA)


def append_news(current: pl.DataFrame, incoming: pl.DataFrame) -> tuple[pl.DataFrame, int]:
    """Add headlines not seen before. Returns the new table and the number of rows added."""
    current = current.select(NEWS_SCHEMA.names()).cast(dict(NEWS_SCHEMA))
    incoming = incoming.select(NEWS_SCHEMA.names()).cast(dict(NEWS_SCHEMA))
    incoming = incoming.sort("first_seen_at").unique(subset=NEWS_KEY, keep="first")
    new = incoming.join(current.select(NEWS_KEY), on=NEWS_KEY, how="anti")
    table = pl.concat([current, new]).sort(["topic", "first_seen_at", "guid"])
    return table, new.height


def read_news(root: Path) -> pl.DataFrame:
    path = root / NEWS_FILE
    if not path.exists():
        return pl.DataFrame(schema=NEWS_SCHEMA)
    return pl.read_parquet(path).cast(dict(NEWS_SCHEMA))


def write_news(root: Path, table: pl.DataFrame) -> bool:
    """Store the news table if it changed. Refuses to drop or change a stored headline."""
    old = read_news(root)
    kept = old.join(table, on=list(NEWS_SCHEMA.names()), how="anti", nulls_equal=True)
    if kept.height:
        raise ValueError(f"refusing to write news: {kept.height} stored headlines would change")
    if old.height == table.height:
        return False
    path = root / NEWS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    table.write_parquet(tmp, statistics=True)
    os.replace(tmp, path)
    return True


def _strip_publisher(title: str, publisher: str) -> str:
    suffix = f" - {publisher}"
    if publisher and title.endswith(suffix) and len(title) > len(suffix):
        return title[: -len(suffix)].strip()
    return title


def _published(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value).astimezone(UTC)
    except (TypeError, ValueError):
        return None
