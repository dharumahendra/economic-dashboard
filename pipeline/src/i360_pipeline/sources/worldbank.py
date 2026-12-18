"""S-01 World Bank: inflation, nominal GDP and real GDP growth for Indonesia (annual).

Two endpoints:
- the current WDI (`/country/IDN/indicator/...`), fetched daily; its values are the latest release;
- the WDI Database Archives (source 57), one response per indicator with every archived release
  ("version", e.g. 201607 = July 2016). Asking per release took 432 requests, and the API often
  leaves those hanging for minutes. Replaying the versions in order rebuilds what was known
  at each release, which is what model training needs (`as_of`). The day of a release is not
  published, only its month, so those versions are dated the 1st of the month and flagged
  `known_from_estimated`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import polars as pl

from i360_pipeline.sources import ParseError, annual, incoming_frame, load_json, observation

SOURCE = "worldbank"
BASE = "https://api.worldbank.org/v2"
COUNTRY = "IDN"
ARCHIVE_SOURCE_ID = "57"
ARCHIVE_TIMEOUT = 300.0  # seconds; an uncached archive response takes 20-80 s to start

# The current WDI sits behind Cloudflare. A cached answer comes in under a second, but an
# uncached one took 19-102 s in probes from a laptop and a GitHub runner on 18 Dec 2026, and
# the origin sometimes answers 502 for a while. Runs on 16 and 17 Dec failed because the
# default 60 s timeout and 40 s of retries gave up too early.
CURRENT_TIMEOUT = 150.0
CURRENT_BACKOFF = (30.0, 90.0, 180.0)  # seconds before each retry, about 5 minutes in all

INDICATORS = {
    "FP.CPI.TOTL.ZG": "wb.cpi.inflation",
    "NY.GDP.MKTP.CD": "wb.gdp.current_usd",
    "NY.GDP.MKTP.KD.ZG": "wb.gdp.real_growth",
}


def current_url(indicator: str) -> str:
    return f"{BASE}/country/{COUNTRY}/indicator/{indicator}?format=json&per_page=200"


def versions_url() -> str:
    return f"{BASE}/sources/{ARCHIVE_SOURCE_ID}/version?format=json&per_page=1000"


def archive_url(indicator: str) -> str:
    return (
        f"{BASE}/sources/{ARCHIVE_SOURCE_ID}/country/{COUNTRY}/series/{indicator}"
        "/version/all/data?format=json&per_page=30000"
    )


def version_date(version: str) -> datetime:
    """`201607` -> 2016-07-01T00:00Z, the earliest moment the July 2016 release can be known."""
    if len(version) != 6 or not version.isdigit() or not 1 <= int(version[4:]) <= 12:
        raise ParseError(f"unexpected archive version id: {version!r}")
    return datetime(int(version[:4]), int(version[4:]), 1, tzinfo=UTC)


def parse_current(payload: bytes, raw_ref: str) -> pl.DataFrame:
    doc = load_json(payload, "worldbank")
    if not isinstance(doc, list) or not doc or not isinstance(doc[0], dict):
        raise ParseError("worldbank: unexpected top-level shape")
    if "message" in doc[0]:
        raise ParseError(f"worldbank: API error {_message(doc[0])}")
    meta = doc[0]
    if int(meta.get("pages", 1)) > 1:
        raise ParseError("worldbank: response has more than one page")
    records = doc[1] if len(doc) > 1 and doc[1] else []

    rows = []
    for rec in records:
        indicator = rec.get("indicator", {}).get("id")
        if rec.get("countryiso3code") != COUNTRY or indicator not in INDICATORS:
            raise ParseError(f"worldbank: unexpected record {indicator!r}")
        if rec.get("value") is None:
            continue
        rows.append(
            observation(
                INDICATORS[indicator],
                annual(_year(rec.get("date"))),
                rec["value"],
                source=SOURCE,
                raw_ref=raw_ref,
            )
        )
    return incoming_frame(rows)


def parse_versions(payload: bytes) -> list[str]:
    """Archive version ids, oldest first."""
    doc = load_json(payload, "worldbank versions")
    try:
        concepts = doc["source"][0]["concept"]
        variables = next(c for c in concepts if c["id"] == "version")["variable"]
        versions = sorted(str(v["id"]) for v in variables)
    except (KeyError, IndexError, TypeError, StopIteration):
        raise ParseError("worldbank versions: unexpected shape") from None
    for version in versions:
        version_date(version)
    return versions


def parse_archive(payload: bytes, raw_ref: str) -> dict[str, pl.DataFrame]:
    """One indicator in every archived release: version id -> its values, oldest release first.

    A release that lists the series without any value maps to an empty frame.
    """
    doc = load_json(payload, "worldbank archive")
    if isinstance(doc, list) and doc and isinstance(doc[0], dict) and "message" in doc[0]:
        raise ParseError(f"worldbank archive: API error {_message(doc[0])}")
    try:
        if int(doc.get("pages", 1)) > 1:
            raise ParseError("worldbank archive: response has more than one page")
        records = doc["source"]["data"] or []
        total = int(doc["total"])
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ParseError("worldbank archive: unexpected shape") from None

    if len(records) != total:
        raise ParseError(f"worldbank archive: {len(records)} of {total} records")

    versions: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        concepts = {v["concept"]: v["id"] for v in rec.get("variable", [])}
        if concepts.get("Country") != COUNTRY:
            raise ParseError(f"worldbank archive: record not for {COUNTRY}")
        version = concepts.get("Version", "")
        version_date(version)  # refuses a malformed id
        rows = versions.setdefault(version, [])
        series = INDICATORS.get(concepts.get("Series", ""))
        if series is None:
            raise ParseError(f"worldbank archive: unexpected series {concepts.get('Series')!r}")
        if rec.get("value") is None:
            continue
        time = concepts.get("Time", "")
        rows.append(
            observation(
                series,
                annual(_year(time.removeprefix("YR"))),
                rec["value"],
                source=SOURCE,
                raw_ref=raw_ref,
            )
        )
    return {version: incoming_frame(rows) for version, rows in sorted(versions.items())}


def _year(value: Any) -> int:
    text = str(value)
    if len(text) != 4 or not text.isdigit():
        raise ParseError(f"worldbank: unexpected year {value!r}")
    return int(text)


def _message(meta: dict[str, Any]) -> str:
    messages = meta.get("message") or [{}]
    first = messages[0] if isinstance(messages, list) and messages else {}
    return f"{first.get('id', '?')} {first.get('key', '')}".strip()
