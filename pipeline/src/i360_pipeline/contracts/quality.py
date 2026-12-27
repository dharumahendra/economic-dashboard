"""Data contracts and quality checks (PLAN §6.4).

`check_batch` runs before a batch is merged:
- schema (pandera): columns, types, nulls, period order, Bronze lineage  -> error
- catalog: the series exists and this source may write it              -> error
- range: values outside the series' plausible range                     -> warning, rows dropped;
  error when more than 1% of the batch is out of range
An error rejects the batch; its Bronze file stays stored.

After the merge, `spike_findings` (daily series, robust z > 5) and `freshness_findings` only warn.
Duplicates and the other bitemporal rules are enforced by `check_invariants` when Silver is written.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

import pandera.errors
import pandera.polars as pa
import polars as pl

from i360_pipeline.catalog import BY_ID, SERIES, Series
from i360_pipeline.contracts.robust import DEFAULT_WINDOW, spike_flags
from i360_pipeline.lake.schema import UTC_TS

MAX_OUT_OF_RANGE = 0.01
FRESHNESS = {
    "daily": timedelta(days=4),
    "event": timedelta(days=50),  # policy meetings: monthly, at most 43 days apart since 2016
    "workday": timedelta(days=7),  # five working days
    "monthly": timedelta(days=45),  # the next month is out by the 10th at the latest
    "annual": timedelta(days=2 * 366),
}


@dataclass(frozen=True)
class Finding:
    check: str  # schema | catalog | range | completeness | spike | freshness
    level: str  # error | warning
    detail: str

    @property
    def is_error(self) -> bool:
        return self.level == "error"


def _finite(data: pa.PolarsData) -> pl.LazyFrame:
    return data.lazyframe.select(pl.col(data.key).is_finite())


INCOMING_CONTRACT = pa.DataFrameSchema(
    {
        "series_id": pa.Column(pl.String, nullable=False),
        "period_start": pa.Column(pl.Date, nullable=False),
        "period_end": pa.Column(pl.Date, nullable=False),
        "value": pa.Column(pl.Float64, pa.Check(_finite, name="finite"), nullable=False),
        "source": pa.Column(pl.String, nullable=False),
        "raw_ref": pa.Column(pl.String, pa.Check.str_startswith("bronze/"), nullable=False),
        "known_from": pa.Column(UTC_TS, nullable=True),
        "known_from_estimated": pa.Column(pl.Boolean, nullable=False),
    },
    checks=[
        pa.Check(
            lambda data: data.lazyframe.select(pl.col("period_end") >= pl.col("period_start")),
            name="period_end >= period_start",
        )
    ],
    strict=True,
)


def check_batch(incoming: pl.DataFrame) -> tuple[pl.DataFrame, list[Finding]]:
    """Validate one incoming batch. Returns the rows to merge and what was found.

    If any finding is an error, the batch must not be merged.
    """
    try:
        INCOMING_CONTRACT.validate(incoming, lazy=True)
    except pandera.errors.SchemaErrors as error:
        cases = error.failure_cases
        preview = ", ".join(
            f"{c}: {k}" for c, k in zip(cases["column"], cases["check"], strict=True)
        )[:300]
        return incoming.clear(), [Finding("schema", "error", preview)]
    except pandera.errors.SchemaError as error:
        return incoming.clear(), [Finding("schema", "error", str(error)[:300])]

    findings: list[Finding] = []
    pairs = incoming.select("series_id", "source").unique()
    for series_id, source in pairs.iter_rows():
        series = BY_ID.get(series_id)
        if series is None:
            findings.append(Finding("catalog", "error", f"unknown series {series_id!r}"))
        elif source not in series.sources:
            findings.append(Finding("catalog", "error", f"{source!r} may not write {series_id}"))
    if findings:
        return incoming.clear(), findings

    bounds = pl.DataFrame(
        {
            "series_id": [s.series_id for s in SERIES],
            "min_value": [s.min_value for s in SERIES],
            "max_value": [s.max_value for s in SERIES],
        }
    )
    checked = incoming.join(bounds, on="series_id", how="left")
    in_range = pl.col("value").is_between(pl.col("min_value"), pl.col("max_value"))
    bad = checked.filter(~in_range)
    if bad.height:
        share = bad.height / incoming.height
        examples = ", ".join(
            f"{s}@{p}={v:g}"
            for s, p, v in bad.select("series_id", "period_start", "value").head(3).iter_rows()
        )
        level = "error" if share > MAX_OUT_OF_RANGE else "warning"
        findings.append(
            Finding("range", level, f"{bad.height} rows ({share:.1%}) out of range: {examples}")
        )
        if level == "error":
            return incoming.clear(), findings
    return checked.filter(in_range).select(incoming.columns), findings


def completeness_findings(
    incoming: pl.DataFrame, expected: Iterable[str], label: str
) -> list[Finding]:
    """Warn for each period in the batch that lacks some of the `expected` series."""
    expected = set(expected)
    rows = incoming.filter(pl.col("series_id").is_in(expected))
    findings = []
    for (period,), group in rows.group_by("period_start", maintain_order=True):
        missing = expected - set(group.get_column("series_id"))
        if missing:
            findings.append(
                Finding("completeness", "warning", f"{label} {period}: {len(missing)} missing")
            )
    return findings


MIN_DAY_SHARE = 0.8
COMPLETE_AFTER = timedelta(days=5)  # 95% of PIHPS prices are published by then


def day_count_findings(latest: pl.DataFrame, today: date, label: str) -> list[Finding]:
    """Warn when the newest day that should be complete has under 80% of the usual rows.

    "Usual" is the median of the 30 stored days before it (PLAN §6.4). Only one day is judged per
    run, so a gap is reported once or twice and not for a month.
    """
    counts = latest.group_by("period_start").len().sort("period_start")
    counts = counts.filter(pl.col("period_start") <= today - COMPLETE_AFTER).tail(31)
    if counts.height < 11:
        return []
    *before, count = counts.get_column("len").to_list()
    usual = statistics.median(before)
    if count >= MIN_DAY_SHARE * usual:
        return []
    day = counts.get_column("period_start")[-1]
    return [Finding("completeness", "warning", f"{label} {day}: {count} rows, usually {usual:.0f}")]


def spike_findings(latest: pl.DataFrame, since: date) -> list[Finding]:
    """Robust-z spikes (TEORI.md DE-5) on daily series, for days from `since` on."""
    findings = []
    for series in (s for s in SERIES if s.frequency in ("daily", "workday") and s.headline):
        rows = latest.filter(pl.col("series_id") == series.series_id).sort("period_start")
        if rows.height <= DEFAULT_WINDOW + 1:
            continue
        flags = spike_flags(rows.get_column("value").to_numpy())
        days = rows.get_column("period_start").to_list()
        for day, flagged in zip(days, flags, strict=True):
            if flagged and day >= since:
                findings.append(Finding("spike", "warning", f"{series.series_id} on {day}"))
    return findings


def freshness_findings(latest: pl.DataFrame, today: date) -> list[Finding]:
    """Warn when a series' newest period is older than its frequency allows (NFR-15)."""
    findings = []
    newest = latest.group_by("series_id").agg(pl.col("period_end").max())
    by_id = dict(newest.iter_rows())
    for series in (s for s in SERIES if s.headline):
        last = by_id.get(series.series_id)
        if last is None:
            if _expected(series):
                findings.append(Finding("freshness", "warning", f"{series.series_id}: no data"))
        elif today - last > FRESHNESS[series.frequency]:
            findings.append(
                Finding("freshness", "warning", f"{series.series_id}: newest period ends {last}")
            )
    return findings


def _expected(series: Series) -> bool:
    # Series fed only by manual values may legitimately be empty.
    return series.sources != ("manual",)
