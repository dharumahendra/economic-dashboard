"""S-04 BPS WebAPI: open unemployment rate by education (var 1179, annual).

A value's key in `datacontent` is the concatenation vervar + var + turvar + tahun + turtahun.
The parser builds each expected key from the listed codes instead of splitting the key, so a
code with more digits cannot shift the fields. The API key is part of the URL: never log it.
"""

from __future__ import annotations

from typing import Any

import polars as pl

from i360_pipeline.catalog import BPS_EDUCATION, unemployment_series_id
from i360_pipeline.sources import ParseError, annual, incoming_frame, load_json, observation

SOURCE = "bps"
UNEMPLOYMENT_VAR = 1179
FIRST_YEAR = 2015
ANNUAL_TURTAHUN = 0  # "Tahun"


def data_url(var: int, year: int, api_key: str) -> str:
    return (
        "https://webapi.bps.go.id/v1/api/list/model/data/lang/ind/domain/0000"
        f"/var/{var}/th/{year - 1900}/key/{api_key}/"
    )


def parse_unemployment(payload: bytes, raw_ref: str) -> pl.DataFrame:
    doc = load_json(payload, "bps")
    if not isinstance(doc, dict) or doc.get("status") != "OK":
        raise ParseError("bps: request not OK")
    if doc.get("data-availability") != "available":
        return incoming_frame([])
    try:
        var = int(doc["var"][0]["val"])
        vervars = {int(v["val"]): str(v["label"]) for v in doc["vervar"]}
        turvars = [str(t["val"]) for t in doc["turvar"]]
        years = {str(t["val"]): str(t["label"]) for t in doc["tahun"]}
        turtahun = [int(t["val"]) for t in doc["turtahun"]]
        content: dict[str, Any] = doc.get("datacontent") or {}
    except (KeyError, IndexError, TypeError, ValueError):
        raise ParseError("bps: unexpected shape") from None
    if var != UNEMPLOYMENT_VAR or turtahun != [ANNUAL_TURTAHUN] or len(turvars) != 1:
        raise ParseError("bps: not the annual var 1179 table")

    rows = []
    for code, label in vervars.items():
        if BPS_EDUCATION.get(code) != label:
            raise ParseError(f"bps: education code {code} is now labelled {label!r}")
        for tahun, year_label in years.items():
            key = f"{code}{var}{turvars[0]}{tahun}{ANNUAL_TURTAHUN}"
            value = content.get(key)
            if value is None or value == "":
                continue  # missing, not zero
            rows.append(
                observation(
                    unemployment_series_id(code),
                    annual(int(year_label)),
                    float(value),
                    source=SOURCE,
                    raw_ref=raw_ref,
                )
            )
    return incoming_frame(rows)
