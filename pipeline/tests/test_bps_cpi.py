"""S-05 monthly CPI: parser on recorded responses, region codes, and what a run fetches."""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from pathlib import Path

import polars as pl
import pytest

from i360_pipeline import catalog
from i360_pipeline.http import Http
from i360_pipeline.lake import latest
from i360_pipeline.regions import bps_cpi_regions, regions
from i360_pipeline.sources import ParseError, bps_cpi
from i360_pipeline.steps import Run, Settings, ingest_bps_cpi, merge_results

FIXTURES = Path(__file__).parent / "fixtures"
REF = "bronze/bps_cpi/2026/12/27/r1-00000000.json"
NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
MTM, INDEX = bps_cpi.TABLES[0], bps_cpi.TABLES[1]
FOOD = next(t for t in bps_cpi.TABLES if t.var == 2212)


def recorded(name: str) -> dict:
    return json.loads((FIXTURES / f"bps_cpi_{name}.json").read_bytes())


def parse(doc: dict, table: bps_cpi.CpiTable, *, first_import: bool = False, now=NOW):
    return bps_cpi.parse_cpi(json.dumps(doc).encode(), table, REF, now, first_import=first_import)


def value(rows: pl.DataFrame, series_id: str, month: date) -> float:
    return rows.filter(series_id=series_id, period_start=month)["value"].item()


def test_every_cpi_city_has_an_official_code_and_a_catalog_entry():
    codes = [code for _, code in bps_cpi_regions().values()]
    assert len(codes) == len(set(codes)) == 151
    assert set(codes) <= set(regions())
    assert bps_cpi_regions()[74] == ("KOTA SURABAYA", "3578")
    assert regions()["3578"].name == "Kota Surabaya"
    for table in bps_cpi.TABLES:
        assert {table.series_id(c) for c in codes} <= set(catalog.BY_ID)


def test_monthly_inflation_uses_the_national_row_and_skips_the_yearly_column():
    rows = parse(recorded("1_126"), MTM)

    assert value(rows, "bps.cpi.mtm.0000", date(2026, 11, 1)) == -0.04
    assert rows["period_start"].max() == date(2026, 11, 1)
    assert rows.height == 5 * 11  # Dili has no values
    november = rows.filter(period_start=date(2026, 11, 1))
    assert set(november["period_end"]) == {date(2026, 11, 30)}
    assert rows["known_from"].null_count() == rows.height  # the merge uses the fetch time


def test_the_yearly_column_is_not_a_thirteenth_month():
    doc = recorded("2245_125")
    doc["datacontent"]["1512245012513"] = 109.0
    rows = parse(doc, INDEX)
    assert rows.height == 5 * 12
    assert value(rows, "bps.cpi.index.3100", date(2025, 1, 1)) == doc["datacontent"]["42224501251"]


def test_a_group_table_keeps_the_group_total_only():
    doc = recorded("2212_125")
    rows = parse(doc, FOOD)
    assert set(rows["series_id"]) == {
        f"bps.cpi.index.group01.{c}" for c in ("0000", "1171", "3100", "3578", "9501")
    }
    assert (
        value(rows, "bps.cpi.index.group01.0000", date(2025, 3, 1))
        == (doc["datacontent"]["151221215511253"])
    )


def test_first_import_dates_values_after_the_latest_known_release():
    rows = parse(recorded("2245_125"), INDEX, first_import=True)
    march = rows.filter(series_id="bps.cpi.index.0000", period_start=date(2025, 3, 1))
    # March 2025 was published on 8 April 2025, after the holidays.
    assert march["known_from"].item() == datetime(2025, 4, 11, tzinfo=UTC)
    assert march["known_from_estimated"].item() is True
    assert bps_cpi.estimated_release(2025, 12) == datetime(2026, 1, 11, tzinfo=UTC)

    early = parse(
        recorded("2245_125"), INDEX, first_import=True, now=datetime(2026, 1, 3, tzinfo=UTC)
    )
    december = early.filter(series_id="bps.cpi.index.0000", period_start=date(2025, 12, 1))
    assert december["known_from"].item() is None  # really fetched before the estimate


def test_a_renamed_place_or_group_breaks_the_contract():
    doc = recorded("2245_125")
    doc["vervar"][0]["label"] = "KOTA LAIN"
    with pytest.raises(ParseError, match="unknown place"):
        parse(doc, INDEX)

    doc = recorded("2212_125")
    doc["turvar"][0]["label"] = "Makanan"
    with pytest.raises(ParseError, match="Makanan, Minuman"):
        parse(doc, FOOD)

    with pytest.raises(ParseError, match="var 2249"):
        parse(recorded("2245_125"), bps_cpi.TABLES[2])


def test_values_that_match_no_expected_key_are_an_error():
    doc = recorded("2245_125")
    doc["datacontent"] = {f"9{k}": v for k, v in doc["datacontent"].items()}
    with pytest.raises(ParseError, match="none matched"):
        parse(doc, INDEX)


# --- the step ------------------------------------------------------------------------------------


class FakeBps:
    """Answers any CPI table with the national row: value = month, plus `bump`."""

    def __init__(self, last_month: date, bump: float = 0.0):
        self.last_month, self.bump, self.asked = last_month, bump, []

    def __call__(self, request, timeout):
        var, th = map(int, re.search(r"/var/(\d+)/th/(\d+)/", request.full_url).groups())
        table = next(t for t in bps_cpi.TABLES if t.var == var)
        year = th + 1900
        self.asked.append((var, year))
        place = 9999 if var == 1 else 151
        total, label = table.total
        content = {
            f"{place}{var}{total}{th}{m}": (100 if table.measure == "index" else 1)
            + m / 10
            + self.bump
            for m in range(1, 13)
            if date(year, m, 1) <= self.last_month
        }
        if not content:
            return b'{"status": "OK", "data-availability": "list-not-available"}'
        return json.dumps(
            {
                "status": "OK",
                "data-availability": "available",
                "var": [{"val": var}],
                "vervar": [{"val": place, "label": "INDONESIA"}],
                "turvar": [{"val": total, "label": label}],
                "tahun": [{"val": th, "label": str(year)}],
                "turtahun": [{"val": n, "label": x} for n, x in bps_cpi.MONTHS.items()],
                "datacontent": content,
            }
        ).encode()


def run_cpi(root: Path, net, now: datetime):
    http = Http(opener=net, pause=0, sleep=lambda _: None, backoff=())
    run = Run(root, "r1", Settings(None, "bps-key", None, None), http=http, clock=lambda: now)
    return merge_results(run, [ingest_bps_cpi(run)])


def test_first_run_imports_all_years_then_only_the_open_ones(tmp_path):
    net = FakeBps(date(2026, 11, 1))
    silver, summary = run_cpi(tmp_path, net, NOW)
    assert summary.rejected == []
    assert len(net.asked) == 10 + 24 * 3
    assert latest(silver).filter(series_id="bps.cpi.mtm.0000").height == 9 * 12 + 11

    # Early January: December 2026 is out, and 2027 has nothing yet.
    net = FakeBps(date(2026, 12, 1))
    january = datetime(2027, 1, 4, 12, tzinfo=UTC)
    silver, summary = run_cpi(tmp_path, net, january)
    assert {year for _, year in net.asked} == {2026, 2027}
    assert (summary.inserted, summary.revised) == (25, 0)
    december = silver.filter(series_id="bps.cpi.yoy.0000", period_start=date(2026, 12, 1))
    assert december["known_from"].item() == january
    assert december["known_from_estimated"].item() is False


def test_a_rerun_changes_nothing_and_a_revision_opens_a_new_version(tmp_path):
    run_cpi(tmp_path, FakeBps(date(2026, 11, 1)), NOW)
    _, same = run_cpi(tmp_path, FakeBps(date(2026, 11, 1)), NOW.replace(day=28))
    assert (same.inserted, same.revised) == (0, 0)

    silver, revised = run_cpi(tmp_path, FakeBps(date(2026, 11, 1), bump=1), NOW.replace(day=29))
    assert revised.revised == 25 * 11  # this year's months of every table
    versions = silver.filter(series_id="bps.cpi.index.0000", period_start=date(2026, 11, 1))
    assert versions["known_until"].to_list() == [NOW.replace(day=29), None]
