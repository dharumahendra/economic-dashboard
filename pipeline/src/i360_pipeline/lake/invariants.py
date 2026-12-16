"""Bitemporal invariants of Silver (TEORI.md DB-1, DE-4) and the append-only rule
(PLAN §6.3 rule 6).

DuckDB has no exclusion constraints, so these rules are checked before every Silver write.
"""

from __future__ import annotations

from dataclasses import dataclass

import duckdb
import polars as pl

from i360_pipeline.lake.schema import KEY, to_silver

# Each query returns (series_id, period_start, detail) for every violating key.
_CHECKS: dict[str, str] = {
    # DB-1.1: at most one open version per key.
    "multiple_open_versions": """
        SELECT series_id, period_start, concat(count(*), ' open versions')
        FROM obs WHERE known_until IS NULL
        GROUP BY series_id, period_start HAVING count(*) > 1
    """,
    # Every closed interval [known_from, known_until) is non-empty.
    "empty_interval": """
        SELECT series_id, period_start,
               concat('known_from ', known_from, ' >= known_until ', known_until)
        FROM obs WHERE known_until IS NOT NULL AND known_from >= known_until
    """,
    # DB-1.2: consecutive versions touch exactly (no gap, no overlap). An open version followed by
    # a later one is also a break; `nxt <> known_until` alone misses it because NULL <> x is NULL.
    "broken_chain": """
        SELECT series_id, period_start,
               concat('known_until ', coalesce(CAST(known_until AS VARCHAR), 'NULL'),
                      ' but next version starts ', nxt)
        FROM (
            SELECT *, lead(known_from) OVER (
                PARTITION BY series_id, period_start ORDER BY known_from
            ) AS nxt
            FROM obs
        )
        WHERE nxt IS NOT NULL AND (known_until IS NULL OR nxt <> known_until)
    """,
    # DE-4 uniqueness of a version.
    "duplicate_version": """
        SELECT series_id, period_start, concat(count(*), ' rows with known_from ', known_from)
        FROM obs GROUP BY series_id, period_start, known_from HAVING count(*) > 1
    """,
}

# Fields of a version that may never change once written.
_FROZEN = ("period_end", "value", "known_from_estimated", "source", "ingest_run_id", "raw_ref")


@dataclass(frozen=True)
class Violation:
    rule: str
    series_id: str
    period_start: str
    detail: str


def check_invariants(table: pl.DataFrame) -> list[Violation]:
    """Return every bitemporal invariant violation in a Silver table (empty list = valid)."""
    table = to_silver(table)
    violations: list[Violation] = []
    with duckdb.connect() as con:
        con.execute("SET TimeZone = 'UTC'")
        con.register("obs", table.to_arrow())
        for rule, sql in _CHECKS.items():
            for series_id, period_start, detail in con.execute(sql).fetchall():
                violations.append(Violation(rule, series_id, str(period_start), detail))
    return violations


def check_append_only(old: pl.DataFrame, new: pl.DataFrame) -> list[Violation]:
    """Check that `new` only adds versions to `old` or closes open ones (PLAN §6.3 rule 6).

    Every old version must still exist with the same fields. The one allowed change is an open
    version (`known_until` NULL) getting a `known_until`.
    """
    old, new = to_silver(old), to_silver(new)
    joined = old.join(new, on=[*KEY, "known_from"], how="left", suffix="_new")
    exists = pl.col("source_new").is_not_null()
    modified = pl.any_horizontal(
        *(pl.col(c).ne_missing(pl.col(f"{c}_new")) for c in _FROZEN),
        pl.col("known_until").is_not_null()
        & pl.col("known_until").ne_missing(pl.col("known_until_new")),
    )

    violations = [
        Violation(
            "row_deleted",
            r["series_id"],
            str(r["period_start"]),
            f"version {r['known_from']} is gone",
        )
        for r in joined.filter(~exists).iter_rows(named=True)
    ]
    violations += [
        Violation(
            "row_modified",
            r["series_id"],
            str(r["period_start"]),
            f"version {r['known_from']} changed",
        )
        for r in joined.filter(exists & modified).iter_rows(named=True)
    ]
    return violations
