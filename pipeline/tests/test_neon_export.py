"""Neon export: desired rows, the diff against stored rows, and the SQL it writes."""

from __future__ import annotations

from datetime import date, datetime

import polars as pl
import pytest

from i360_pipeline.lake import empty_silver, latest, merge
from i360_pipeline.serve import neon
from lake_factories import T0, incoming, row


def silver_latest(*rows: dict) -> pl.DataFrame:
    return latest(merge(empty_silver(), incoming(*rows), known_at=T0, run_id="r1").table)


def day(d: date) -> dict:
    return {"period_start": d, "period_end": d}


LATEST = silver_latest(
    row(1.91, series_id="wb.cpi.inflation", period_start=date(2025, 1, 1)),
    row(500.0, series_id="wb.cpi.inflation", period_start=date(1966, 1, 1)),  # before FIRST_YEAR
    row(1.44e12, series_id="wb.gdp.current_usd", period_start=date(2025, 1, 1)),
    row(5.1, series_id="wb.gdp.real_growth", period_start=date(2025, 1, 1)),
    row(1.39e12, series_id="wb.gdp.current_usd", period_start=date(2024, 1, 1)),
    row(16_000.0, series_id="fx.usd_idr", source="exchangerate_api", **day(date(2026, 12, 14))),
    row(
        4.31, series_id="bps.unemployment.education.5", source="bps", period_start=date(2025, 1, 1)
    ),
)


def test_desired_rows_follow_the_typescript_shapes():
    wanted = neon.desired_rows(LATEST)

    assert wanted["InflationData"] == {
        (date(2025, 1, 1), "Inflation"): {"value": 1.91, "source": "World Bank API"}
    }
    assert wanted["GDPData"][(date(2025, 1, 1),)] == {
        "value": 1.44e12,
        "growth": 5.1,
        "source": "World Bank API",
    }
    assert wanted["GDPData"][(date(2024, 1, 1),)]["growth"] is None
    assert wanted["ExchangeRate"] == {
        (date(2026, 12, 14), "USD"): {
            "rate": 16_000.0,
            "buyRate": 15_760,
            "sellRate": 16_239,  # floor(16000 * 1.015) in floating point, as in TS
            "source": "Exchange Rate API",
        }
    }
    assert wanted["UnemploymentData"] == {
        (2025, "Diploma I/II/III"): {"percentage": 4.31, "source": "BPS API Indonesia"}
    }


def test_plan_inserts_missing_updates_changed_and_ignores_equal_rows():
    desired = neon.desired_rows(LATEST)["ExchangeRate"] | {
        (date(2026, 12, 13), "USD"): {"rate": 15_990.0, "buyRate": 1, "sellRate": 2, "source": "x"},
        (date(2026, 12, 12), "USD"): {"rate": 15_980.0, "buyRate": 1, "sellRate": 2, "source": "x"},
    }
    stored = [
        # the TypeScript cron stored a time of day: matched on the calendar day, not duplicated
        ("id-14", datetime(2026, 12, 14, 13, 5), "USD", 15_000.0, 14_775.0, 15_225.0),
        ("id-13", datetime(2026, 12, 13), "USD", 15_990.0, 1.0, 2.0),  # equal: untouched
    ]

    plan = neon.plan_table(neon.FX, desired, stored)

    assert [r["date"] for r in plan.inserts] == [date(2026, 12, 12)]
    assert [row_id for row_id, _ in plan.updates] == ["id-14"]
    assert plan.summary() == "ExchangeRate: +1 new, ~1 changed"


def test_source_label_alone_does_not_cause_an_update():
    desired = {(2025, "SMP"): {"percentage": 3.8, "source": "BPS API Indonesia"}}
    stored = [("id", 2025, "SMP", 3.8, "old label")]
    plan = neon.plan_table(neon.UNEMPLOYMENT, desired, stored)
    assert plan.inserts == [] and plan.updates == []


def test_null_growth_is_compared_as_null():
    desired = {(date(2024, 1, 1),): {"value": 1.0, "growth": None, "source": "s"}}
    same = neon.plan_table(neon.GDP, desired, [("a", datetime(2024, 1, 1), 1.0, None, "s")])
    changed = neon.plan_table(neon.GDP, desired, [("a", datetime(2024, 1, 1), 1.0, 5.0, "s")])
    assert same.updates == [] and len(changed.updates) == 1


class FakeCursor:
    def __init__(self, stored: dict[str, list[tuple]]):
        self.stored = stored
        self.statements: list[tuple[str, list]] = []
        self._result: list[tuple] = []

    def execute(self, query: str, params=None):
        self.statements.append((query, list(params or [])))
        if query.startswith("SELECT"):
            table = query.split('FROM "')[1].split('"')[0]
            self._result = self.stored.get(table, [])

    def fetchall(self):
        return self._result


def test_export_writes_only_inserts_and_updates_never_deletes():
    cur = FakeCursor({"InflationData": [("old", datetime(2025, 1, 1), "Inflation", 2.37, "BI")]})

    plans = neon.plan_export(cur, LATEST)
    neon.apply_plans(cur, plans)

    writes = [(q, p) for q, p in cur.statements if not q.startswith("SELECT")]
    assert not any("DELETE" in q for q, _ in writes)
    update = next((q, p) for q, p in writes if q.startswith('UPDATE "InflationData"'))
    assert update == (
        'UPDATE "InflationData" SET "value" = %s, "source" = %s WHERE id = %s',
        [1.91, "World Bank API", "old"],
    )
    fx_insert = next((q, p) for q, p in writes if q.startswith('INSERT INTO "ExchangeRate"'))
    assert fx_insert[1] == [
        datetime(2026, 12, 14),
        "USD",
        16_000.0,
        15_760,
        16_239,
        "Exchange Rate API",
    ]
    assert "gen_random_uuid()::text" in fx_insert[0]


@pytest.mark.parametrize("table", neon.TABLES)
def test_select_matches_rows_on_the_calendar_day(table):
    sql = table.select_sql()
    assert sql.startswith("SELECT id, ")
    if "date" in table.key:
        assert '"date"::date' in sql
