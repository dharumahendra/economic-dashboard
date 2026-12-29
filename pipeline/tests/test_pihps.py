"""S-06 PIHPS: parser on a recorded response, fetch spans, yearly Silver files and the step."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import polars as pl
import pytest

from i360_pipeline import catalog
from i360_pipeline.contracts.quality import day_count_findings
from i360_pipeline.http import Http
from i360_pipeline.lake import (
    read_silver,
    read_silver_year,
    scan_silver_years,
    silver_years,
    write_silver,
    write_silver_year,
)
from i360_pipeline.regions import pihps_regions, regions
from i360_pipeline.sources import ParseError, pihps
from i360_pipeline.sources.pihps import Span
from i360_pipeline.steps import Run, Settings, ingest_pihps, merge_results, post_merge_findings
from lake_factories import T0, T1, silver, version

FIXTURE = Path(__file__).parent / "fixtures" / "pihps_com_16_2026-11.json"
REF = "bronze/pihps/2026/12/18/r1-00000000.json"
NOVEMBER = Span(date(2026, 11, 1), date(2026, 11, 30))
NOW = datetime(2026, 12, 18, 12, tzinfo=UTC)


def recorded() -> dict:
    return json.loads(FIXTURE.read_bytes())


def parse(doc: dict, span: Span = NOVEMBER, *, history: bool = False, now: datetime = NOW):
    return pihps.parse_grid(json.dumps(doc).encode(), "com_16", span, REF, now, history=history)


def test_every_pihps_place_has_one_official_code_and_a_catalog_entry():
    codes = list(pihps_regions().values())
    assert len(codes) == len(set(codes)) == 204
    assert set(codes) <= set(regions())
    assert pihps_regions()["Bali", "Kota Singaraja"] == "5108"
    for commodity in catalog.PIHPS_COMMODITIES:
        assert {catalog.pihps_series_id(commodity, c) for c in codes} <= set(catalog.BY_ID)


def test_grid_rows_become_daily_prices_per_region():
    rows, unknown = parse(recorded())

    assert unknown == set()
    national = rows.filter(series_id="pihps.trad.cabai_rawit_merah.0000").sort("period_start")
    assert national.row(0, named=True) == {
        "series_id": "pihps.trad.cabai_rawit_merah.0000",
        "period_start": date(2026, 11, 2),
        "period_end": date(2026, 11, 2),
        "value": 93_650.0,
        "source": "pihps",
        "raw_ref": REF,
        "known_from": None,
        "known_from_estimated": False,
    }
    regions_seen = {s.rsplit(".", 1)[1] for s in rows["series_id"]}
    # Tabanan and Badung are listed with a trailing space.
    assert {"0000", "5100", "5171", "5108", "5102", "5103", "9400", "9471"} <= regions_seen


def test_a_dash_is_missing_and_not_zero():
    doc = recorded()
    before = parse(doc)[0].height
    doc["data"][0]["02/11/2026"] = "-"
    assert parse(doc)[0].height == before - 1


def test_history_is_dated_two_weeks_after_the_price_unless_fetched_earlier():
    rows, _ = parse(recorded(), history=True, now=datetime(2026, 12, 1, tzinfo=UTC))
    national = rows.filter(series_id="pihps.trad.cabai_rawit_merah.0000")
    by_day = {r["period_start"]: r for r in national.iter_rows(named=True)}

    old = by_day[date(2026, 11, 2)]
    assert (old["known_from"], old["known_from_estimated"]) == (
        datetime(2026, 11, 16, tzinfo=UTC),
        True,
    )
    fresh = by_day[date(2026, 11, 30)]
    assert (fresh["known_from"], fresh["known_from_estimated"]) == (None, False)


def test_a_city_belongs_to_the_province_above_it_and_unknown_places_are_reported():
    doc = recorded()
    doc["data"][2]["name"] = "Kota Baru Sekali"
    rows, unknown = parse(doc)
    assert unknown == {"Bali/Kota Baru Sekali"}
    assert rows.filter(pl.col("series_id").str.ends_with(".5171")).height == 0
    assert rows.filter(pl.col("series_id").str.ends_with(".5108")).height > 0


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["data"][0].update({"11/02/2026": "1,000"}), "unexpected column"),
        (lambda d: d["data"][0].update({"02/11/2026": "1.000"}), "unexpected price"),
        (lambda d: d["data"][0].update(name="Nasional"), "national row"),
        (lambda d: d["data"][1].pop("level"), "unexpected row"),
        (lambda d: d.update(data=[]), "no data list"),
    ],
)
def test_an_unexpected_answer_breaks_the_contract(change, message):
    doc = recorded()
    change(doc)
    with pytest.raises(ParseError, match=message):
        parse(doc)


def reference(**renamed: str) -> bytes:
    rows = [
        {"id": c, "name": renamed.get(c, spec.name), "denomination": "kg"}
        for c, spec in catalog.PIHPS_COMMODITIES.items()
    ]
    return json.dumps({"data": rows}).encode()


def test_a_commodity_id_with_another_name_is_refused():
    pihps.check_reference(reference())
    with pytest.raises(ParseError, match="com_16 is now"):
        pihps.check_reference(reference(com_16="Cabai Lain"))


# --- spans ---------------------------------------------------------------------------------------


def test_recent_span_covers_30_days_or_the_whole_outage():
    today = date(2026, 12, 18)
    month = [Span(date(2026, 11, 18), today)]
    assert pihps.recent_spans(None, today) == month
    assert pihps.recent_spans(date(2026, 12, 17), today) == month
    outage = pihps.recent_spans(date(2026, 7, 10), today)
    assert outage == [
        Span(date(2026, 7, 10), date(2026, 10, 9)),
        Span(date(2026, 10, 10), today),
    ]


def test_history_walks_back_in_quarters_without_holes_until_2018():
    oldest, spans = date(2026, 11, 18), []
    while step := pihps.history_spans(oldest):
        assert len(step) <= 5
        spans += step
        oldest = step[-1].start
    assert oldest == pihps.FIRST_DAY
    for newer, older in pairwise(spans):
        assert older.end == newer.start - timedelta(days=1)
    assert pihps.history_spans(date(2018, 1, 2)) == []  # 1 January had no city prices


# --- yearly Silver -------------------------------------------------------------------------------


def price(value: float, known_from: datetime, known_until=None, day: date = date(2026, 11, 2)):
    series_id = "pihps.trad.gula_lokal.0000"
    row = version(
        value, known_from, known_until, series_id=series_id, period_start=day, source="pihps"
    )
    return row | {"period_end": day}


def test_yearly_sources_live_in_their_own_files(tmp_path):
    table = silver(price(1.0, T0))
    assert write_silver_year(tmp_path, "pihps", 2026, table)
    assert not write_silver_year(tmp_path, "pihps", 2026, table)  # unchanged, not rewritten

    assert silver_years(tmp_path, "pihps") == [2026]
    assert read_silver_year(tmp_path, "pihps", 2026).equals(table)
    assert read_silver_year(tmp_path, "pihps", 2025).height == 0
    assert read_silver(tmp_path).height == 0
    assert scan_silver_years(tmp_path, "pihps", [2025, 2026]).collect().height == 1
    with pytest.raises(ValueError, match="write_silver_year"):
        write_silver(tmp_path, table)
    with pytest.raises(ValueError, match="do not belong"):
        write_silver_year(tmp_path, "pihps", 2025, table)


def test_yearly_files_keep_the_bitemporal_rules(tmp_path):
    write_silver_year(tmp_path, "pihps", 2026, silver(price(1.0, T0)))
    with pytest.raises(ValueError, match="multiple_open_versions"):
        write_silver_year(tmp_path, "pihps", 2026, silver(price(1.0, T0), price(2.0, T1)))
    with pytest.raises(ValueError, match="row_modified"):
        write_silver_year(tmp_path, "pihps", 2026, silver(price(9.0, T0)))


# --- the step ------------------------------------------------------------------------------------


class FakeBi:
    """Serves a national and a Bali price for every weekday, within the days it is asked for."""

    def __init__(self, revise: date | None = None, fail_before: date | None = None):
        self.revise, self.fail_before, self.spans = revise, fail_before, []

    def __call__(self, request, timeout):
        parts = urlsplit(request.full_url)
        if parts.path.endswith("GetRefCommodityAndCategory"):
            return reference()
        query = parse_qs(parts.query)
        start = date.fromisoformat(query["start_date"][0])
        end = date.fromisoformat(query["end_date"][0])
        if self.fail_before and start < self.fail_before:
            raise TimeoutError
        self.spans.append((start, end))
        price = catalog.PIHPS_COMMODITIES[query["comcat_id"][0]].min_price * 2
        cells = {}
        for i in range((end - start).days + 1):
            day = start + timedelta(days=i)
            if day.weekday() < 5:
                cells[f"{day:%d/%m/%Y}"] = f"{price + 50 * (day == self.revise):,.0f}"
        rows = [("I", "Semua Provinsi", 0), ("II", "Bali", 1)]
        return json.dumps(
            {"data": [{"no": n, "name": x, "level": lv, **cells} for n, x, lv in rows]}
        ).encode()


def run_prices(root: Path, net, now: datetime):
    http = Http(opener=net, pause=0, sleep=lambda _: None, backoff=())
    run = Run(root, "r1", Settings(None, None, None, None), http=http, clock=lambda: now)
    return merge_results(run, [ingest_pihps(run)])


def test_a_refusal_by_the_bi_firewall_is_named_as_such(tmp_path):
    page = b"The requested URL was rejected. Your support ID is: 123456"
    _, summary = run_prices(
        tmp_path, lambda request, timeout: page, datetime(2025, 12, 31, tzinfo=UTC)
    )
    assert summary.rejected == ["pihps"]
    assert "bi.go.id refused the request" in summary.findings["pihps"][0].detail


@pytest.fixture
def short_history(monkeypatch):
    monkeypatch.setattr(pihps, "HISTORY_MONTHS_PER_RUN", 2)
    monkeypatch.setattr(pihps, "CHUNK_MONTHS", 1)
    monkeypatch.setattr(pihps, "FIRST_DAY", date(2025, 8, 1))


def test_runs_extend_the_history_back_and_stop_at_the_first_day(tmp_path, short_history):
    now = datetime(2025, 12, 31, 12, tzinfo=UTC)
    net = FakeBi()
    _, first = run_prices(tmp_path, net, now)
    assert first.rejected == [] and first.revised == 0
    assert min(net.spans)[0] == date(2025, 10, 1)

    run_prices(tmp_path, FakeBi(), now + timedelta(days=1))
    assert silver_years(tmp_path, "pihps") == [2025, 2026]

    net = FakeBi()
    _, third = run_prices(tmp_path, net, now + timedelta(days=2))
    assert min(net.spans)[0] == date(2025, 12, 3)  # 2025-08-01 is stored: only recent days
    assert (third.inserted, third.revised) == (2 * 21, 0)  # Friday 2 January

    stored = scan_silver_years(tmp_path, "pihps").collect()
    days = stored["period_start"].unique()
    expected = [
        d
        for i in range(155)
        if (d := date(2025, 8, 1) + timedelta(days=i)).weekday() < 5 and d <= date(2026, 1, 2)
    ]
    assert sorted(days) == expected  # no holes


def test_a_corrected_price_becomes_a_new_version(tmp_path, short_history):
    run_prices(tmp_path, FakeBi(), NOW)
    later = NOW + timedelta(hours=20)
    _, summary = run_prices(tmp_path, FakeBi(revise=date(2026, 12, 10)), later)

    assert summary.revised == 2 * 21
    versions = read_silver_year(tmp_path, "pihps", 2026).filter(
        series_id="pihps.trad.gula_lokal.5100", period_start=date(2026, 12, 10)
    )
    assert versions["value"].to_list() == [10_000.0, 10_050.0]
    assert versions["known_until"].to_list() == [later, None]


def test_a_failing_history_request_keeps_the_recent_days(tmp_path, short_history):
    _, summary = run_prices(tmp_path, FakeBi(fail_before=date(2026, 10, 1)), NOW)

    assert summary.rejected == []
    assert [(f.check, f.level) for f in summary.findings["pihps"]] == [("history", "warning")]
    stored = scan_silver_years(tmp_path, "pihps").collect()
    assert stored["period_start"].min() == date(2026, 10, 19)  # the quarter before stayed


def test_checks_look_at_national_prices_only(tmp_path, short_history):
    silver_table, _ = run_prices(tmp_path, FakeBi(), NOW)
    details = [f.detail for f in post_merge_findings(tmp_path, silver_table, NOW.date())]
    assert not any("pihps" in d for d in details)

    late = [f.detail for f in post_merge_findings(tmp_path, silver_table, date(2026, 12, 28))]
    assert "pihps.trad.gula_lokal.0000: newest period ends 2026-12-18" in late
    assert not any(d.startswith("pihps") and ".5100" in d for d in late)


def test_a_thin_day_is_reported():
    days = [date(2026, 11, 2) + timedelta(days=i) for i in range(40)]
    today = days[-1] + timedelta(days=5)

    def rows(last: int) -> pl.DataFrame:
        counts = [10] * 39 + [last]
        return pl.DataFrame(
            {"period_start": [d for d, n in zip(days, counts, strict=True) for _ in range(n)]}
        )

    assert day_count_findings(rows(8), today, "x") == []
    finding = day_count_findings(rows(7), today, "x")[0]
    assert (finding.check, finding.detail) == (
        "completeness",
        "x 2026-12-11: 7 rows, usually 10",
    )
