"""Silver -> Gold with dbt, and the Gold export and run records against a real PostgreSQL.

The database tests need `TEST_DATABASE_URL`, an empty throwaway database (python-ci.yml starts one);
without it they are skipped. They drop and recreate its `public` schema.
"""

from __future__ import annotations

import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import polars as pl
import pytest

from i360_pipeline.contracts.quality import Finding
from i360_pipeline.gold import GoldError, build_gold, read_mart
from i360_pipeline.lake import write_silver, write_silver_year
from i360_pipeline.serve.gold import TablesMissing, export_gold
from i360_pipeline.serve.runs import RunRecord, record_run, source_checks
from i360_pipeline.steps import _write_catalog
from lake_factories import T0, T1, silver, version

MIGRATIONS = Path(__file__).parents[2] / "web" / "prisma" / "migrations"
DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
JAN, FEB = date(2026, 1, 1), date(2026, 2, 1)


def cpi(value: float, known_from: datetime, known_until=None, *, series: str, month: date = JAN):
    row = version(
        value, known_from, known_until, series_id=series, period_start=month, source="bps"
    )
    return row | {"period_end": month + timedelta(days=27)}


def price(value: float, day: date, region: str = "0000", known_from=T0, known_until=None):
    series = f"pihps.trad.gula_lokal.{region}"
    row = version(
        value, known_from, known_until, series_id=series, period_start=day, source="pihps"
    )
    return row | {"period_end": day}


def lake(root: Path, *, revised: float = 0.6) -> Path:
    write_silver(
        root,
        silver(
            cpi(0.5, T0, T1, series="bps.cpi.mtm.0000"),
            cpi(revised, T1, series="bps.cpi.mtm.0000"),
            cpi(0.2, T1, series="bps.cpi.mtm.0000", month=FEB),
            cpi(0.9, T0, series="bps.cpi.mtm.3578"),
            cpi(101.0, T0, series="bps.cpi.index.group01.0000"),
            cpi(102.0, T0, series="bps.cpi.index.group01.3578"),
            version(16_000.0, T0, series_id="fx.jisdor", source="bi"),
        ),
    )
    write_silver_year(
        root,
        "pihps",
        2026,
        silver(
            price(10_000.0, date(2026, 1, 5)),
            price(11_000.0, date(2026, 1, 6), known_until=T1),
            price(12_000.0, date(2026, 1, 6), known_from=T1),
            price(13_000.0, date(2026, 1, 12)),
            price(9_000.0, date(2026, 1, 5), "3500"),
            price(8_000.0, date(2026, 1, 5), "3578"),
        ),
    )
    _write_catalog(root)
    return root


@pytest.fixture(scope="module")
def built(tmp_path_factory) -> Path:
    root = lake(tmp_path_factory.mktemp("lake"))
    build_gold(root)
    return root


def test_observation_serves_current_values_of_small_series(built):
    rows = read_mart(built, "observation")
    values = {(s, p): v for s, p, v in rows.select("series_id", "period_start", "value").rows()}
    assert values == {
        ("bps.cpi.mtm.0000", JAN): 0.6,
        ("bps.cpi.mtm.0000", FEB): 0.2,
        ("bps.cpi.mtm.3578", JAN): 0.9,
        ("bps.cpi.index.group01.0000", JAN): 101.0,  # groups for the country only, no daily fx
    }


def test_revisions_hold_every_version_of_revised_values_only(built):
    rows = read_mart(built, "observation_revision")
    assert rows.select(
        "series_id", "period_start", "value", "known_from", "known_until"
    ).rows() == [
        ("bps.cpi.mtm.0000", JAN, 0.5, T0, T1),
        ("bps.cpi.mtm.0000", JAN, 0.6, T1, None),
    ]


def test_weekly_prices_average_current_prices_of_country_and_provinces(built):
    rows = read_mart(built, "food_price_weekly").rows()
    assert rows == [
        ("gula_lokal", "0000", date(2026, 1, 5), 11_000.0, 2),
        ("gula_lokal", "0000", date(2026, 1, 12), 13_000.0, 1),
        ("gula_lokal", "3500", date(2026, 1, 5), 9_000.0, 1),
    ]


def test_series_say_how_fresh_they_are(built):
    rows = {r["series_id"]: r for r in read_mart(built, "series").iter_rows(named=True)}
    assert set(rows) == {
        *("bps.cpi.mtm.0000", "bps.cpi.mtm.3578", "bps.cpi.index.group01.0000"),
        *("fx.jisdor", "pihps.trad.gula_lokal.0000"),
    }
    sugar = rows["pihps.trad.gula_lokal.0000"]
    assert (sugar["newest_period"], sugar["last_change"]) == (date(2026, 1, 12), T1)


def test_gold_works_before_the_first_food_prices_and_reports_failures(tmp_path):
    write_silver(tmp_path, silver(cpi(0.5, T0, series="bps.cpi.mtm.0000")))
    with pytest.raises(GoldError, match="series"):
        build_gold(tmp_path)  # no catalog file yet
    _write_catalog(tmp_path)
    counts = build_gold(tmp_path)
    assert counts["observation"] == 1 and counts["food_price_weekly"] == 0


# --- PostgreSQL ----------------------------------------------------------------------------------


@pytest.fixture
def database():
    if not DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    assert urlsplit(DATABASE_URL).hostname in ("localhost", "127.0.0.1"), "never a real database"
    import psycopg

    def connect():
        return psycopg.connect(DATABASE_URL)

    with connect() as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    return connect


def migrate(connect) -> None:
    with connect() as conn:
        for file in sorted(MIGRATIONS.glob("*/migration.sql")):
            conn.execute(file.read_text(encoding="utf-8"))


def changes(results) -> dict[str, tuple[int, int]]:
    return {r.table: (r.new, r.changed) for r in results}


def test_export_writes_only_what_changed(database, built, tmp_path):
    migrate(database)
    expected = {
        "Series": (5, 0),
        "Observation": (4, 0),
        "ObservationRevision": (2, 0),
        "FoodPriceWeekly": (3, 0),
        "CommodityPrice": (3, 0),
    }
    assert changes(export_gold(database, built, dry_run=True)) == expected
    assert changes(export_gold(database, built, dry_run=False)) == expected  # dry run wrote nothing
    nothing = {table: (0, 0) for table in expected}
    assert changes(export_gold(database, built, dry_run=False)) == nothing

    build_gold(lake(tmp_path, revised=0.7))
    changed = changes(export_gold(database, tmp_path, dry_run=False))
    assert changed == nothing | {"Observation": (0, 1), "ObservationRevision": (0, 1)}
    with database() as conn:
        value = conn.execute(
            'SELECT value FROM "Observation" WHERE "seriesId" = %s AND "periodStart" = %s',
            ["bps.cpi.mtm.0000", JAN],
        ).fetchone()
        day = conn.execute('SELECT date, unit FROM "CommodityPrice" ORDER BY date').fetchone()
    assert value == (0.7,)
    assert day == (datetime(2026, 1, 5), "IDR/kg")


def test_missing_tables_are_named(database, built):
    with pytest.raises(TablesMissing, match="Series"):
        export_gold(database, built, dry_run=False)


def test_a_run_is_recorded_with_its_checks(database):
    migrate(database)
    checks = source_checks(
        {"bps": [], "fx": [Finding("fetch", "error", "fx: HTTP 502")]},
        ["fx"],
        [Finding("freshness", "warning", "fx.jisdor: newest period ends 2026-12-01")],
    )
    now = datetime(2026, 12, 27, 12, tzinfo=UTC)
    record_run(database, RunRecord("r1", now, now + timedelta(minutes=2), False, checks=checks))

    with database() as conn:
        run = conn.execute('SELECT id, status, "startedAt" FROM "PipelineRun"').fetchall()
        stored = conn.execute(
            'SELECT source, "check", level, detail FROM "DataQualityCheck" ORDER BY position'
        ).fetchall()
    assert run == [("r1", "failed", now)]
    assert stored == [
        ("bps", "source", "ok", "merged"),
        ("fx", "source", "error", "not merged"),
        ("fx", "fetch", "error", "fx: HTTP 502"),
        ("bi", "freshness", "warning", "fx.jisdor: newest period ends 2026-12-01"),
    ]


def test_marts_are_readable_as_parquet(built):
    assert pl.read_parquet(built / "gold" / "food_price_daily.parquet").height == 3
