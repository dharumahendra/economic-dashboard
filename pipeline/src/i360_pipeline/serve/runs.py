"""Record each run and its checks in Neon, for the site's `/pipeline` page (PLAN §6.4, F-32)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from i360_pipeline.catalog import BY_ID
from i360_pipeline.contracts.quality import Finding
from i360_pipeline.serve.gold import require_tables


@dataclass(frozen=True)
class Check:
    source: str
    check: str
    level: str  # ok | warning | error
    detail: str


@dataclass
class RunRecord:
    run_id: str
    started_at: datetime
    finished_at: datetime
    success: bool
    inserted: int = 0
    revised: int = 0
    unchanged: int = 0
    lake_commit: str | None = None
    checks: list[Check] = field(default_factory=list)


def source_checks(
    findings: dict[str, list[Finding]], rejected: Iterable[str], warnings: Iterable[Finding]
) -> list[Check]:
    """One "source" row per source, then every finding. `warnings` come from after the merge."""
    rejected = set(rejected)
    checks = []
    for source, found in findings.items():
        failed = source in rejected or any(f.is_error for f in found)
        level = "error" if failed else "ok"
        detail = "not merged" if source in rejected else "partly merged" if failed else "merged"
        checks.append(Check(source, "source", level, detail))
    for source, found in findings.items():
        checks += [Check(source, f.check, f.level, f.detail) for f in found]
    checks += [Check(_source_of(f), f.check, f.level, f.detail) for f in warnings]
    return checks


def _source_of(finding: Finding) -> str:
    """Source of the series a finding starts with, such as `fx.jisdor: newest period ends ...`."""
    series = BY_ID.get(finding.detail.split(" ")[0].rstrip(":"))
    return series.sources[0] if series else finding.detail.split(" ")[0]


def record_run(connect: Callable[[], Any], record: RunRecord) -> None:
    with connect() as conn, conn.transaction(), conn.cursor() as cur:
        require_tables(cur, ["PipelineRun", "DataQualityCheck"])
        cur.execute(
            'INSERT INTO "PipelineRun" (id, "startedAt", "finishedAt", status, inserted, revised, '
            'unchanged, "lakeCommit") VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
            [
                record.run_id,
                record.started_at,
                record.finished_at,
                "success" if record.success else "failed",
                record.inserted,
                record.revised,
                record.unchanged,
                record.lake_commit,
            ],
        )
        cur.executemany(
            'INSERT INTO "DataQualityCheck" ("runId", position, source, "check", level, detail) '
            "VALUES (%s, %s, %s, %s, %s, %s)",
            [
                [record.run_id, i, c.source, c.check, c.level, c.detail]
                for i, c in enumerate(record.checks)
            ],
        )
