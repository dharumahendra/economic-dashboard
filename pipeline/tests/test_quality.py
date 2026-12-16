"""Quality checks (PLAN §6.4)."""

from __future__ import annotations

from datetime import date, timedelta

import polars as pl

from i360_pipeline.contracts.quality import (
    check_batch,
    completeness_findings,
    freshness_findings,
    spike_findings,
)
from i360_pipeline.lake import empty_silver, latest, merge
from lake_factories import T0, incoming, row

GROWTH = "wb.gdp.real_growth"


def growth_rows(values: list[float]) -> pl.DataFrame:
    return incoming(
        *(row(v, series_id=GROWTH, period_start=date(1960 + i, 1, 1)) for i, v in enumerate(values))
    )


def test_a_clean_batch_passes_unchanged():
    batch = growth_rows([5.0, 4.5])
    rows, findings = check_batch(batch)
    assert findings == [] and rows.equals(batch)


def test_schema_break_rejects_the_batch():
    batch = growth_rows([5.0]).with_columns(raw_ref=pl.lit("s3://elsewhere"))
    rows, findings = check_batch(batch)
    assert rows.height == 0
    assert [(f.check, f.level) for f in findings] == [("schema", "error")]


def test_period_end_before_start_is_a_schema_error():
    batch = growth_rows([5.0]).with_columns(period_end=pl.lit(date(1959, 1, 1)))
    _, findings = check_batch(batch)
    assert findings[0].check == "schema" and findings[0].is_error


def test_unknown_series_or_source_is_rejected():
    _, unknown = check_batch(incoming(row(1.0, series_id="wb.nope")))
    _, wrong_source = check_batch(incoming(row(1.0, series_id=GROWTH, source="bps")))
    assert [f.check for f in unknown] == ["catalog"]
    assert "may not write" in wrong_source[0].detail


def test_few_out_of_range_rows_are_dropped_with_a_warning():
    batch = growth_rows([5.0] * 199 + [99.0])  # 0.5% out of range
    rows, findings = check_batch(batch)
    assert rows.height == 199
    assert [(f.check, f.level) for f in findings] == [("range", "warning")]


def test_many_out_of_range_rows_reject_the_batch():
    batch = growth_rows([5.0] * 98 + [99.0, 99.0])  # 2% out of range
    rows, findings = check_batch(batch)
    assert rows.height == 0 and findings[0].is_error


def test_completeness_warns_per_incomplete_period():
    batch = incoming(
        row(1.0, series_id="a"), row(2.0, series_id="b", period_start=date(2025, 1, 1))
    )
    findings = completeness_findings(batch, ["a", "b"], "test")
    assert len(findings) == 2 and all(f.level == "warning" for f in findings)


def fx_silver(values: list[float], start: date) -> pl.DataFrame:
    days = [start + timedelta(days=i) for i in range(len(values))]
    batch = incoming(
        *(
            row(v, series_id="fx.usd_idr", period_start=d, period_end=d, source="frankfurter")
            for d, v in zip(days, values, strict=True)
        )
    )
    return merge(empty_silver(), batch, known_at=T0, run_id="r1").table


def test_spike_on_a_new_day_is_a_warning():
    calm = [16_000 + (i % 5) for i in range(70)]
    silver = latest(fx_silver([*calm, 19_000], date(2026, 1, 1)))
    last = silver["period_start"].max()

    findings = spike_findings(silver, since=last)

    assert [(f.check, f.level) for f in findings] == [("spike", "warning")]
    assert spike_findings(silver, since=last + timedelta(days=1)) == []


def test_stale_series_are_reported():
    silver = latest(fx_silver([16_000.0], date(2026, 12, 1)))
    findings = freshness_findings(silver, today=date(2026, 12, 14))
    details = [f.detail for f in findings]
    assert any(d.startswith("fx.usd_idr: newest period") for d in details)
    assert "wb.gdp.real_growth: no data" in details
    assert not any(d.startswith("bps.cpi.inflation.dec_yoy") for d in details)  # manual-only
