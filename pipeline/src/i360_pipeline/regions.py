"""Regions and their official BPS codes (kode wilayah), the join key between sources.

`data/regions.csv` lists every region used by a series: `0000` is the country, `3500` a province,
`3578` a city or regency. The two other files say what each source calls them:

- `data/bps_cpi_regions.csv`: the internal ids of the 2022=100 CPI tables.
- `data/pihps_regions.csv`: the province and city names of Bank Indonesia's food price grid.

Codes come from the BPS WebAPI (its domain list, and var 1, which is keyed by them). Cities of the
Papuan provinces created in 2022 have their new codes (`9501` Merauke); PIHPS still reports the two
old provinces, `9100` and `9400`.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA = Path(__file__).parent / "data"
NATIONAL = "0000"


@dataclass(frozen=True)
class Region:
    code: str
    name: str
    level: str  # national | province | city


def _rows(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@cache
def regions() -> dict[str, Region]:
    return {r["code"]: Region(**r) for r in _rows("regions.csv")}


@cache
def bps_cpi_regions() -> dict[int, tuple[str, str]]:
    """Internal id in the 2022=100 CPI tables -> (label BPS uses, kode wilayah)."""
    return {int(r["vervar"]): (r["label"], r["code"]) for r in _rows("bps_cpi_regions.csv")}


@cache
def pihps_regions() -> dict[tuple[str, str], str]:
    """(province, city) as PIHPS names them -> kode wilayah. City is empty for a province row."""
    return {(r["province"], r["city"]): r["code"] for r in _rows("pihps_regions.csv")}
