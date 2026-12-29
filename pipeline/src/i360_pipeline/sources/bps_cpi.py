"""S-05 BPS WebAPI: monthly consumer prices for 150 cities and the country.

| table            | BPS vars  | from | content                                     |
|------------------|-----------|------|---------------------------------------------|
| mtm              | 1         | 2017 | monthly inflation, spans three base years   |
| index, yoy       | 2245,2249 | 2024 | CPI (2022=100) and year-on-year inflation   |
| index, yoy group | 2212-2222, 2250-2260 | 2024 | the same for 11 expenditure groups |

A run fetches each table from the year of its newest stored month to the current year, so December
values released in January and a pipeline that was down for months are both picked up. A table that
Silver does not know yet is fetched from its first year.

When a value became known: the fetch time, except for that first import. Its months are dated the
start (UTC) of the 11th of the next month and flagged as estimated. BPS normally publishes in the
first working days, but holidays pushed it to 8 April 2025 and 9 May 2022, so an earlier date would
let a backtest see a value before it existed (TEORI.md DB-3).
"""

from __future__ import annotations

import calendar
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

import polars as pl

from i360_pipeline.catalog import CPI_GROUPS, cpi_series_id
from i360_pipeline.regions import NATIONAL, bps_cpi_regions, regions
from i360_pipeline.sources import ParseError, incoming_frame, load_json, observation

SOURCE = "bps"
BRONZE = "bps_cpi"
RELEASED_BY_DAY = 11
_MONTH_NAMES = (
    *("Januari", "Februari", "Maret", "April", "Mei", "Juni"),
    *("Juli", "Agustus", "September", "Oktober", "November", "Desember"),
)
MONTHS = dict(enumerate((*_MONTH_NAMES, "Tahunan"), start=1))
_VAR1_NATIONAL = 9999
_VAR1_SKIPPED = {5400: "DILI"}  # listed by BPS, without values
_NO_TURVAR = (0, "Tidak ada")
# BPS id and label of each group's own total; the other `turvar` entries are its sub-groups.
_GROUP_TOTAL = {
    1: (1551, "Makanan, Minuman dan Tembakau"),
    2: (1555, "Pakaian dan Alas Kaki"),
    3: (1558, "Perumahan, Air, Listrik dan Bahan Bakar Rumah"),
    4: (1563, "Perlengkapan, Peralatan dan Pemeliharaan Rutin Rumah Tangga"),
    5: (1570, "Kesehatan"),
    6: (1575, "Transportasi"),
    7: (1580, "Informasi, Komunikasi dan Jasa Keuangan"),
    8: (1585, "Rekreasi, Olahraga dan Budaya"),
    9: (1592, "Pendidikan"),
    10: (1597, "Penyediaan Makanan dan Minuman / Restoran"),
    11: (1599, "Perawatan Pribadi dan Jasa Lainnya"),
}


@dataclass(frozen=True)
class CpiTable:
    var: int
    measure: str  # index | mtm | yoy
    first_year: int
    group: int | None = None

    @property
    def total(self) -> tuple[int, str]:
        return _NO_TURVAR if self.group is None else _GROUP_TOTAL[self.group]

    def series_id(self, region: str) -> str:
        return cpi_series_id(self.measure, region, self.group)


TABLES: tuple[CpiTable, ...] = (
    CpiTable(1, "mtm", 2017),
    CpiTable(2245, "index", 2024),
    CpiTable(2249, "yoy", 2024),
    *(CpiTable(2211 + g, "index", 2024, g) for g in CPI_GROUPS),
    *(CpiTable(2249 + g, "yoy", 2024, g) for g in CPI_GROUPS),
)


def years_to_fetch(silver_latest: pl.DataFrame, table: CpiTable, today: date) -> range:
    newest = newest_month(silver_latest, table)
    return range(newest.year if newest else table.first_year, today.year + 1)


def newest_month(silver_latest: pl.DataFrame, table: CpiTable) -> date | None:
    rows = silver_latest.filter(pl.col("series_id") == table.series_id(NATIONAL))
    value = rows.get_column("period_start").max()
    return value if isinstance(value, date) else None


def month_period(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def estimated_release(year: int, month: int) -> datetime:
    following = (year + 1, 1) if month == 12 else (year, month + 1)
    return datetime(*following, RELEASED_BY_DAY, tzinfo=UTC)


def parse_cpi(
    payload: bytes, table: CpiTable, raw_ref: str, fetched_at: datetime, *, first_import: bool
) -> pl.DataFrame:
    doc = load_json(payload, "bps cpi")
    if not isinstance(doc, dict) or doc.get("status") != "OK":
        raise ParseError(f"bps cpi var {table.var}: request not OK")
    if doc.get("data-availability") != "available":
        return incoming_frame([])
    try:
        var = int(doc["var"][0]["val"])
        places = {int(v["val"]): str(v["label"]) for v in doc["vervar"]}
        turvars = {int(t["val"]): str(t["label"]) for t in doc["turvar"]}
        years = {int(t["val"]): int(t["label"]) for t in doc["tahun"]}
        months = {int(t["val"]): str(t["label"]) for t in doc["turtahun"]}
        content: Mapping[str, Any] = doc.get("datacontent") or {}
    except (KeyError, IndexError, TypeError, ValueError):
        raise ParseError(f"bps cpi var {table.var}: unexpected shape") from None

    total, total_label = table.total
    if var != table.var or turvars.get(total) != total_label:
        raise ParseError(f"bps cpi: not the var {table.var} table with {total_label!r}")
    if any(MONTHS.get(number) != label for number, label in months.items()):
        raise ParseError(f"bps cpi var {table.var}: unexpected months")

    rows = []
    for place, label in places.items():
        region = _region(table, place, label)
        if region is None:
            continue
        for tahun, year in years.items():
            for month in months:
                value = content.get(f"{place}{var}{total}{tahun}{month}")
                if month > 12 or value is None or value == "":
                    continue  # 13 is the year as a whole; a missing value is not zero
                known = estimated_release(year, month) if first_import else None
                if known is not None and known > fetched_at:
                    known = None
                rows.append(
                    observation(
                        table.series_id(region),
                        month_period(year, month),
                        _number(value, table),
                        source=SOURCE,
                        raw_ref=raw_ref,
                        known_from=known,
                        estimated=known is not None,
                    )
                )
    if content and not rows:
        raise ParseError(f"bps cpi var {table.var}: values present but none matched")
    return incoming_frame(rows)


def _region(table: CpiTable, place: int, label: str) -> str | None:
    """Kode wilayah of a table row; a place that is new or renamed breaks the contract."""
    if table.var == 1:  # keyed by kode wilayah itself
        if place == _VAR1_NATIONAL and label == "INDONESIA":
            return NATIONAL
        if _VAR1_SKIPPED.get(place) == label:
            return None
        code = f"{place:04d}"
        if code in regions():
            return code
    else:
        known_label, code = bps_cpi_regions().get(place, ("", ""))
        if known_label == label:
            return code
    raise ParseError(f"bps cpi var {table.var}: unknown place {place} {label!r}")


def _number(value: Any, table: CpiTable) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ParseError(f"bps cpi var {table.var}: {value!r} is not a number") from None
