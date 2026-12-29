"""Export the Gold marts to their Neon tables (PLAN §6.5; TEORI.md DB-2, DB-5, DE-2).

Each mart is copied into a temporary table and merged with one statement, all marts in one
transaction. Only new and changed rows are written, so a rerun writes nothing, and nothing is ever
deleted. The comparison happens in Neon: the stored rows are not downloaded.

The tables come from a Prisma migration that the database owner applies. Until then the export is
skipped with a message, so the tables the site already reads keep getting their data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import polars as pl

from i360_pipeline.catalog import PIHPS_COMMODITIES
from i360_pipeline.gold import read_mart


@dataclass(frozen=True)
class GoldTable:
    name: str
    mart: str
    key: tuple[str, ...]  # columns of the table's unique constraint
    columns: dict[str, str]  # Neon column -> mart column, key columns included
    generated_id: bool = False  # the table has a text `id` without a default


# `Series` first: `Observation` refers to it.
TABLES = (
    GoldTable(
        "Series",
        "series",
        ("id",),
        {
            "id": "series_id",
            "name": "name",
            "unit": "unit",
            "frequency": "frequency",
            "source": "source",
            "license": "license",
            "description": "description",
            "headline": "headline",
            "newestPeriod": "newest_period",
            "lastChange": "last_change",
        },
    ),
    GoldTable(
        "Observation",
        "observation",
        ("seriesId", "periodStart"),
        {
            "seriesId": "series_id",
            "periodStart": "period_start",
            "periodEnd": "period_end",
            "value": "value",
            "knownFrom": "known_from",
            "knownFromEstimated": "known_from_estimated",
        },
    ),
    GoldTable(
        "ObservationRevision",
        "observation_revision",
        ("seriesId", "periodStart", "knownFrom"),
        {
            "seriesId": "series_id",
            "periodStart": "period_start",
            "knownFrom": "known_from",
            "knownUntil": "known_until",
            "value": "value",
            "knownFromEstimated": "known_from_estimated",
            "source": "source",
        },
    ),
    GoldTable(
        "FoodPriceWeekly",
        "food_price_weekly",
        ("commodity", "region", "weekStart"),
        {
            "commodity": "commodity",
            "region": "region",
            "weekStart": "week_start",
            "price": "price",
            "days": "days",
        },
    ),
    GoldTable(
        "CommodityPrice",
        "food_price_daily",
        ("date", "commodity"),
        {
            "date": "day",
            "commodity": "commodity",
            "price": "price",
            "unit": "unit",
            "source": "source",
        },
        generated_id=True,
    ),
)


class TablesMissing(RuntimeError):
    """The Prisma migration that creates the Gold tables has not been applied."""


@dataclass(frozen=True)
class TableResult:
    table: str
    new: int
    changed: int

    def summary(self) -> str:
        return f"{self.table}: +{self.new} new, ~{self.changed} changed"


def export_gold(connect: Callable[[], Any], root: Path, *, dry_run: bool) -> list[TableResult]:
    with connect() as conn, conn.transaction(), conn.cursor() as cur:
        require_tables(cur, [t.name for t in TABLES])
        return [_export_table(cur, t, _rows(root, t), dry_run=dry_run) for t in TABLES]


def require_tables(cur: Any, names: list[str]) -> None:
    cur.execute(
        "SELECT n FROM unnest(%s::text[]) AS n WHERE to_regclass(quote_ident(n)) IS NULL", [names]
    )
    missing = [row[0] for row in cur.fetchall()]
    if missing:
        raise TablesMissing(f"apply the Prisma migration first, missing: {', '.join(missing)}")


def _rows(root: Path, table: GoldTable) -> pl.DataFrame:
    mart = read_mart(root, table.mart)
    if table.name == "CommodityPrice":
        known = {spec.slug for spec in PIHPS_COMMODITIES.values()}
        mart = mart.filter(pl.col("commodity").is_in(known)).with_columns(
            unit=pl.lit("IDR/kg"), source=pl.lit("PIHPS Bank Indonesia")
        )
    return mart.select(pl.col(source).alias(name) for name, source in table.columns.items())


def _export_table(cur: Any, table: GoldTable, rows: pl.DataFrame, *, dry_run: bool) -> TableResult:
    target, stage = _q(table.name), _q(f"stage_{table.name}")
    columns = ", ".join(map(_q, table.columns))
    values = [c for c in table.columns if c not in table.key]
    same_key = " AND ".join(f"t.{_q(c)} = s.{_q(c)}" for c in table.key)
    differs = (
        f"({', '.join(f't.{_q(c)}' for c in values)}) IS DISTINCT FROM "
        f"({', '.join(f's.{_q(c)}' for c in values)})"
    )

    cur.execute(
        f"CREATE TEMP TABLE {stage} ON COMMIT DROP AS SELECT {columns} FROM {target} WITH NO DATA"
    )
    with cur.copy(f"COPY {stage} ({columns}) FROM STDIN") as copy:
        for row in rows.iter_rows():
            copy.write_row(row)
    first_key = f"t.{_q(table.key[0])}"
    cur.execute(
        f"SELECT count(*) FILTER (WHERE {first_key} IS NULL), "
        f"count(*) FILTER (WHERE {first_key} IS NOT NULL AND {differs}) "
        f"FROM {stage} AS s LEFT JOIN {target} AS t ON {same_key}"
    )
    new, changed = cur.fetchone()
    if not dry_run and (new or changed):
        id_column = "id, " if table.generated_id else ""
        id_value = "gen_random_uuid()::text, " if table.generated_id else ""
        updates = ", ".join(f"{_q(c)} = EXCLUDED.{_q(c)}" for c in values)
        cur.execute(
            f"INSERT INTO {target} ({id_column}{columns}) "
            f"SELECT {id_value}{', '.join(f's.{_q(c)}' for c in table.columns)} "
            f"FROM {stage} AS s LEFT JOIN {target} AS t ON {same_key} "
            f"WHERE {first_key} IS NULL OR {differs} "
            f"ON CONFLICT ({', '.join(map(_q, table.key))}) DO UPDATE SET {updates}"
        )
    return TableResult(table.name, new, changed)


def _q(name: str) -> str:
    return f'"{name}"'
