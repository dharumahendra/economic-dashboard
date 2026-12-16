"""Export the latest Silver values to the Neon tables the website already reads (PLAN §6.5, SP-1a).

The export is a diff, not a blind upsert: it reads what is stored, then inserts missing rows and
updates rows whose numbers changed, in one transaction. It never deletes. Rows are matched on the
calendar day rather than the exact timestamp, so the old TypeScript rows (stored with a time of day)
are updated instead of duplicated. `plan_export` alone is a dry run.

Row shapes and `source` strings follow the TypeScript ingest so the pages keep working unchanged.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Protocol

import polars as pl

from i360_pipeline.catalog import BPS_EDUCATION, unemployment_series_id

FIRST_YEAR = 1990  # the website shows 1990 on (the TypeScript ingest kept the latest 35 years)
FX_SPREAD = 0.015  # buy/sell = mid -/+ 1.5%, as in web/services/economic/exchangerate-api.ts
TOLERANCE = 1e-9

SOURCE_LABELS = {
    "worldbank": "World Bank API",
    "manual": "Manual",
    "exchangerate_api": "Exchange Rate API",
    "frankfurter": "Frankfurter",
    "bps": "BPS API Indonesia",
}


class Cursor(Protocol):
    def execute(self, query: str, params: Sequence[Any] | None = None) -> Any: ...
    def fetchall(self) -> list[tuple[Any, ...]]: ...


@dataclass(frozen=True)
class Table:
    name: str
    key: tuple[str, ...]  # identifies a row; the first key column may be a timestamp
    numbers: tuple[str, ...]  # compared; a difference triggers an UPDATE
    extra: tuple[str, ...] = ()  # written on INSERT/UPDATE but not compared (e.g. `source`)
    filters: Mapping[str, Any] = field(default_factory=dict)  # fixed key values, e.g. currency

    def select_sql(self) -> str:
        cols = ", ".join(_q(c) for c in (*self.numbers, *self.extra))
        keys = ", ".join(_day(c) for c in self.key)
        where = " AND ".join(f"{_q(c)} = %s" for c in self.filters) or "TRUE"
        return f'SELECT id, {keys}, {cols} FROM "{self.name}" WHERE {where}'


INFLATION = Table("InflationData", ("date", "category"), ("value",), ("source",))
GDP = Table("GDPData", ("date",), ("value", "growth"), ("source",))
FX = Table(
    "ExchangeRate",
    ("date", "currency"),
    ("rate", "buyRate", "sellRate"),
    ("source",),
    {"currency": "USD"},
)
UNEMPLOYMENT = Table("UnemploymentData", ("year", "category"), ("percentage",), ("source",))
TABLES = (INFLATION, GDP, FX, UNEMPLOYMENT)


@dataclass
class TablePlan:
    table: Table
    inserts: list[dict[str, Any]] = field(default_factory=list)
    updates: list[tuple[str, dict[str, Any]]] = field(default_factory=list)  # (id, new values)

    def summary(self) -> str:
        return f"{self.table.name}: +{len(self.inserts)} new, ~{len(self.updates)} changed"


def desired_rows(latest: pl.DataFrame) -> dict[str, dict[tuple[Any, ...], dict[str, Any]]]:
    """Rows each table should hold, keyed like `Table.key` (dates as `date`)."""
    by_series: dict[str, dict[date, tuple[float, str]]] = {}
    for series_id, start, value, source in latest.select(
        "series_id", "period_start", "value", "source"
    ).iter_rows():
        by_series.setdefault(series_id, {})[start] = (value, source)

    def annual(series_id: str) -> dict[date, tuple[float, str]]:
        rows = by_series.get(series_id, {})
        return {d: v for d, v in rows.items() if d.year >= FIRST_YEAR}

    inflation = {
        (d, "Inflation"): {"value": v, "source": SOURCE_LABELS[s]}
        for d, (v, s) in annual("wb.cpi.inflation").items()
    }
    growth = annual("wb.gdp.real_growth")
    gdp = {
        (d,): {
            "value": v,
            "growth": growth[d][0] if d in growth else None,
            "source": SOURCE_LABELS[s],
        }
        for d, (v, s) in annual("wb.gdp.current_usd").items()
    }
    fx = {
        (d, "USD"): {
            "rate": v,
            "buyRate": math.floor(v * (1 - FX_SPREAD)),
            "sellRate": math.floor(v * (1 + FX_SPREAD)),
            "source": SOURCE_LABELS[s],
        }
        for d, (v, s) in by_series.get("fx.usd_idr", {}).items()
    }
    unemployment = {
        (d.year, label): {"percentage": v, "source": SOURCE_LABELS[s]}
        for code, label in BPS_EDUCATION.items()
        for d, (v, s) in by_series.get(unemployment_series_id(code), {}).items()
    }
    return {
        INFLATION.name: inflation,
        GDP.name: gdp,
        FX.name: fx,
        UNEMPLOYMENT.name: unemployment,
    }


def plan_table(
    table: Table, desired: Mapping[tuple[Any, ...], dict[str, Any]], stored: list[tuple[Any, ...]]
) -> TablePlan:
    """Compare desired rows with stored rows (`id, *key, *numbers, *extra`)."""
    width = len(table.key)
    existing: dict[tuple[Any, ...], list[tuple[str, tuple[Any, ...]]]] = {}
    for row in stored:
        key = tuple(_as_day(k) for k in row[1 : 1 + width])
        numbers = row[1 + width : 1 + width + len(table.numbers)]
        existing.setdefault(key, []).append((row[0], numbers))

    plan = TablePlan(table)
    for key, values in sorted(desired.items(), key=lambda kv: tuple(map(str, kv[0]))):
        wanted = tuple(values[c] for c in table.numbers)
        rows = existing.get(key)
        if not rows:
            plan.inserts.append({**dict(zip(table.key, key, strict=True)), **values})
            continue
        for row_id, numbers in rows:
            if not all(_same(a, b) for a, b in zip(numbers, wanted, strict=True)):
                plan.updates.append((row_id, values))
    return plan


def plan_export(cur: Cursor, latest: pl.DataFrame) -> list[TablePlan]:
    wanted = desired_rows(latest)
    plans = []
    for table in TABLES:
        cur.execute(table.select_sql(), list(table.filters.values()))
        plans.append(plan_table(table, wanted[table.name], cur.fetchall()))
    return plans


def apply_plans(cur: Cursor, plans: list[TablePlan]) -> None:
    """Write the plans. Run inside a transaction: all tables change together or not at all."""
    for plan in plans:
        table = plan.table
        columns = (*table.numbers, *table.extra)
        update = (
            f'UPDATE "{table.name}" SET '
            + ", ".join(f"{_q(c)} = %s" for c in columns)
            + " WHERE id = %s"
        )
        for row_id, values in plan.updates:
            cur.execute(update, [*(values[c] for c in columns), row_id])

        insert_cols = (*table.key, *columns)
        insert = (
            f'INSERT INTO "{table.name}" (id, '
            + ", ".join(_q(c) for c in insert_cols)
            + ") VALUES (gen_random_uuid()::text, "
            + ", ".join(["%s"] * len(insert_cols))
            + ")"
        )
        for row in plan.inserts:
            cur.execute(insert, [_db_value(row[c]) for c in insert_cols])


def export(connect: Callable[[], Any], latest: pl.DataFrame, *, dry_run: bool) -> list[TablePlan]:
    """Plan and (unless `dry_run`) apply the export in one transaction."""
    with connect() as conn, conn.transaction(), conn.cursor() as cur:
        plans = plan_export(cur, latest)
        if not dry_run:
            apply_plans(cur, plans)
    return plans


def _q(column: str) -> str:
    return f'"{column}"'


def _day(column: str) -> str:
    return f'"{column}"::date' if column == "date" else _q(column)


def _as_day(value: Any) -> Any:
    return value.date() if isinstance(value, datetime) else value


def _db_value(value: Any) -> Any:
    # Prisma `DateTime` columns are `timestamp without time zone` holding UTC: write midnight.
    if isinstance(value, date) and not isinstance(value, datetime):
        return datetime(value.year, value.month, value.day)
    return value


def _same(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return math.isclose(float(a), float(b), rel_tol=TOLERANCE, abs_tol=TOLERANCE)
