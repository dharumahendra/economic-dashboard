"""Bitemporal SCD type 2 merge into Silver (docs/PLAN.md §6.3; TEORI.md DB-1, DB-2, DE-2).

The merge is a pure function: (current Silver, incoming batch, run time) -> new Silver. It never
deletes a row and never changes `value`; the only change to an existing row is closing its open
version by setting `known_until`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import duckdb
import polars as pl

from i360_pipeline.lake.schema import (
    KEY,
    MANUAL_SOURCE,
    SORT_ORDER,
    require_utc,
    to_incoming,
    to_silver,
)

DEFAULT_TOLERANCE = 1e-9

# Decide per incoming row (rules 1-5 of PLAN §6.3). `c` is the open version of the same key.
_DECISION_SQL = """
CREATE TEMP TABLE decision AS
SELECT
    i.*,
    c.known_from AS cur_known_from,
    CASE
        WHEN c.series_id IS NULL                        THEN 'insert'  -- rule 4: new key
        WHEN i.source = $manual AND c.source <> $manual THEN 'skip'    -- rule 5: official wins
        WHEN c.source = $manual AND i.source <> $manual THEN 'revise'  -- rule 5: close manual
        WHEN abs(i.value - c.value) <= $tolerance       THEN 'skip'    -- rule 2: same value
        ELSE 'revise'                                                  -- rule 3: new value
    END AS action
FROM incoming AS i
LEFT JOIN current_silver AS c
    ON  c.series_id = i.series_id
    AND c.period_start = i.period_start
    AND c.known_until IS NULL
"""

# Existing rows, with the open version of every revised key closed at the run time, plus the new
# versions. UNION ALL keeps every existing row (rule 6: no DELETE).
_RESULT_SQL = """
SELECT
    c.series_id, c.period_start, c.period_end, c.value, c.known_from,
    CASE WHEN r.series_id IS NOT NULL THEN CAST($known_at AS TIMESTAMPTZ)
         ELSE c.known_until END AS known_until,
    c.known_from_estimated, c.source, c.ingest_run_id, c.raw_ref
FROM current_silver AS c
LEFT JOIN (SELECT series_id, period_start FROM decision WHERE action = 'revise') AS r
    ON  r.series_id = c.series_id
    AND r.period_start = c.period_start
    AND c.known_until IS NULL
UNION ALL
SELECT
    series_id, period_start, period_end, value,
    CASE WHEN action = 'insert' THEN coalesce(known_from, CAST($known_at AS TIMESTAMPTZ))
         ELSE CAST($known_at AS TIMESTAMPTZ) END,
    CAST(NULL AS TIMESTAMPTZ),
    CASE WHEN action = 'insert' AND known_from IS NOT NULL THEN known_from_estimated
         ELSE $known_at_estimated END,
    source, $run_id, raw_ref
FROM decision
WHERE action IN ('insert', 'revise')
"""


@dataclass(frozen=True)
class MergeResult:
    table: pl.DataFrame
    inserted: int  # new keys
    revised: int  # keys whose open version was closed and replaced
    unchanged: int  # incoming rows that changed nothing

    @property
    def changed(self) -> bool:
        return self.inserted > 0 or self.revised > 0


class MergeError(ValueError):
    """The incoming batch cannot be merged without breaking a Silver rule."""


def merge(
    current: pl.DataFrame,
    incoming: pl.DataFrame,
    *,
    known_at: datetime,
    run_id: str,
    tolerance: float = DEFAULT_TOLERANCE,
    known_at_estimated: bool = False,
) -> MergeResult:
    """Merge one batch of observations into Silver.

    `known_at` is when this batch became known (normally the Bronze fetch time). Using a value
    taken from the data rather than the wall clock keeps the merge deterministic, so replaying the
    same Bronze files rebuilds the same Silver.

    Set `known_at_estimated` when `known_at` itself is an estimate, such as the month of an
    archived release: every version that starts at `known_at` is then flagged as estimated.
    """
    require_utc(known_at, "known_at")
    if not run_id:
        raise MergeError("run_id must not be empty")
    current = to_silver(current)
    incoming = to_incoming(incoming)

    duplicates = incoming.group_by(KEY).len().filter(pl.col("len") > 1)
    if duplicates.height:
        raise MergeError(
            f"incoming batch has {duplicates.height} duplicate (series_id, period_start) keys"
        )

    future = incoming.filter(pl.col("known_from") > known_at).height
    if future:
        raise MergeError(f"{future} incoming rows have known_from after known_at")

    params = {
        "manual": MANUAL_SOURCE,
        "tolerance": tolerance,
        "known_at": known_at,
        "run_id": run_id,
        "known_at_estimated": known_at_estimated,
    }
    with duckdb.connect() as con:
        con.execute("SET TimeZone = 'UTC'")
        con.register("current_silver", current.to_arrow())
        con.register("incoming", incoming.to_arrow())
        con.execute(_DECISION_SQL, {k: params[k] for k in ("manual", "tolerance")})

        # Bitemporal time only moves forward: a new version cannot start before the one it closes.
        backwards = con.execute(
            "SELECT count(*) FROM decision"
            " WHERE action = 'revise' AND cur_known_from >= CAST($known_at AS TIMESTAMPTZ)",
            {"known_at": known_at},
        ).fetchone()
        if backwards and backwards[0]:
            raise MergeError(
                f"{backwards[0]} revisions would start at or before the version they close"
            )

        counts = dict(
            con.execute("SELECT action, count(*) FROM decision GROUP BY action").fetchall()
        )
        result_params = {k: params[k] for k in ("known_at", "run_id", "known_at_estimated")}
        result = con.sql(_RESULT_SQL, params=result_params).pl()

    table = to_silver(result).sort(SORT_ORDER)
    return MergeResult(
        table=table,
        inserted=counts.get("insert", 0),
        revised=counts.get("revise", 0),
        unchanged=counts.get("skip", 0),
    )
