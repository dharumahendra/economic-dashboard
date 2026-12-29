"""Dagster assets for the daily run (PLAN §4.4, §8.3 `daily.yml`).

    lake -> backfill -> worldbank, fx, bps, bps_cpi, bi_rate, jisdor, food_prices, manual, news
         -> silver
         -> press_releases -> lake_commit; silver -> gold; then neon_export

Every run works in a fresh directory: `lake` pulls Silver from the Hugging Face dataset, the source
assets add Bronze files, `silver` checks and merges, `gold` builds the marts, `lake_commit` pushes
everything as one dataset commit, and `neon_export` copies the latest values to Neon only after that
commit exists. With `local`, nothing is pulled or pushed (for trying a run against a local lake
directory).
"""

# No `from __future__ import annotations` here: Dagster reads the annotations at runtime.
import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dagster as dg

from i360_pipeline.contracts.quality import Finding
from i360_pipeline.gold import build_gold
from i360_pipeline.lake import latest, read_silver
from i360_pipeline.lake.hf_sync import HfHub, LakeSnapshot, pull, push
from i360_pipeline.serve import neon
from i360_pipeline.serve.gold import TablesMissing, export_gold
from i360_pipeline.sources import bi
from i360_pipeline.sources.bps import FIRST_YEAR
from i360_pipeline.steps import (
    MergeSummary,
    NewsResult,
    PressResult,
    Run,
    Settings,
    SourceResult,
    ingest_bi,
    ingest_bps,
    ingest_bps_cpi,
    ingest_fx,
    ingest_fx_legacy,
    ingest_manual,
    ingest_news,
    ingest_pihps,
    ingest_press,
    ingest_worldbank,
    ingest_worldbank_archive,
    merge_results,
    new_run_id,
    post_merge_findings,
)

BPS_RECENT_YEARS = 3  # BPS revises recent years; older years only change through the backfill


class PipelineConfig(dg.Config):
    lake_dir: str = "lake"
    local: bool = False  # no pull/push: work on the lake directory as it is
    export: str = "apply"  # apply | dry-run | skip
    backfill: bool = False  # one-time history import; needs an empty lake


@dataclass
class Lake:
    run: Run
    config: PipelineConfig
    hub: HfHub | None = None
    snapshot: LakeSnapshot | None = None


@dataclass
class SilverOutcome:
    summary: MergeSummary
    warnings: list[Finding] = field(default_factory=list)


class PipelineError(RuntimeError):
    """A step failed in a way that must stop the run. The message never holds a secret."""


@dg.asset
def lake(config: PipelineConfig) -> Lake:
    if config.export not in ("apply", "dry-run", "skip"):
        raise PipelineError(f"export must be apply, dry-run or skip, not {config.export!r}")
    settings = Settings.from_env()
    root = Path(config.lake_dir)
    run = Run(root, new_run_id(datetime.now(UTC), os.environ.get("GITHUB_RUN_ID")), settings)
    if config.local:
        return Lake(run, config)
    if not settings.lake_repo:
        raise PipelineError("HF_LAKE_REPO is not set")
    hub = HfHub()
    return Lake(run, config, hub, pull(hub, settings.lake_repo, root))


@dg.asset
def backfill(lake: Lake) -> MergeSummary | None:
    """History import, run once on an empty lake: WDI archive, Neon USD/IDR, all BPS years.

    All or nothing: if one source fails, the run stops before anything is pushed. A lake with part
    of the history would no longer be empty, so the missing part could never be imported (DB-2).
    """
    run = lake.run
    empty = read_silver(run.root).height == 0
    if not lake.config.backfill:
        if empty:
            # A daily run on an empty lake would make the archive backfill impossible later.
            raise PipelineError("the lake is empty: run once with --backfill first")
        return None
    if not empty:
        raise PipelineError("backfill needs an empty lake: Silver already has observations")
    results = [
        ingest_worldbank_archive(run),
        ingest_fx_legacy(run, _read_neon_fx(run.settings)),
        ingest_bps(run, range(FIRST_YEAR, run.clock().year + 1)),
    ]
    _, summary = merge_results(run, results)
    failed = [
        f"{name}: {finding.detail}"
        for name, findings in summary.findings.items()
        for finding in findings
        if finding.is_error
    ]
    if failed or summary.rejected:
        raise PipelineError(f"backfill incomplete, nothing is stored ({'; '.join(failed)})")
    return summary


@dg.asset(deps=[backfill])
def worldbank(lake: Lake) -> SourceResult:
    return ingest_worldbank(lake.run)


@dg.asset(deps=[backfill])
def fx(lake: Lake) -> SourceResult:
    return ingest_fx(lake.run)


@dg.asset(deps=[backfill])
def bps(lake: Lake) -> SourceResult:
    year = lake.run.clock().year
    return ingest_bps(lake.run, range(year - BPS_RECENT_YEARS + 1, year + 1))


@dg.asset(deps=[backfill])
def bps_cpi(lake: Lake) -> SourceResult:
    return ingest_bps_cpi(lake.run)


@dg.asset(deps=[backfill])
def bi_rate(lake: Lake) -> SourceResult:
    return ingest_bi(lake.run, bi.POLICY_RATE)


@dg.asset(deps=[backfill])
def jisdor(lake: Lake) -> SourceResult:
    return ingest_bi(lake.run, bi.JISDOR)


@dg.asset(deps=[backfill])
def food_prices(lake: Lake) -> SourceResult:
    return ingest_pihps(lake.run)


@dg.asset(deps=[backfill])
def manual(lake: Lake) -> SourceResult:
    return ingest_manual(lake.run)


@dg.asset(deps=[backfill])
def news(lake: Lake) -> NewsResult:
    return ingest_news(lake.run)


@dg.asset
def silver(
    lake: Lake,
    worldbank: SourceResult,
    fx: SourceResult,
    bps: SourceResult,
    bps_cpi: SourceResult,
    bi_rate: SourceResult,
    jisdor: SourceResult,
    food_prices: SourceResult,
    manual: SourceResult,
) -> SilverOutcome:
    run = lake.run
    sources = [worldbank, fx, bps, bps_cpi, bi_rate, jisdor, food_prices, manual]
    table, summary = merge_results(run, sources)
    return SilverOutcome(summary, post_merge_findings(run.root, table, run.clock().date()))


@dg.asset(deps=[silver])
def press_releases(lake: Lake) -> PressResult:
    """After `silver`, because the merged BI-Rate decisions say which texts are missing."""
    return ingest_press(lake.run)


@dg.asset
def lake_commit(
    lake: Lake, silver: SilverOutcome, news: NewsResult, press_releases: PressResult
) -> str | None:
    if lake.config.local or lake.hub is None or lake.snapshot is None:
        return None
    s = silver.summary
    message = (
        f"pipeline run {lake.run.run_id}: +{s.inserted} new, ~{s.revised} revised, "
        f"{news.added} headlines, {press_releases.added} press releases"
    )
    return push(lake.hub, lake.snapshot, lake.run.root, message=message)


@dg.asset(deps=[silver])
def gold(lake: Lake) -> dict[str, int]:
    """Marts for the website, rebuilt from Silver with dbt and tested (rows per mart)."""
    return build_gold(lake.run.root)


@dg.asset
def neon_export(lake: Lake, gold: dict[str, int], lake_commit: str | None) -> list[str]:
    """Copy the latest values to Neon, after the lake commit (the lake is the source of truth)."""
    mode = lake.config.export
    if mode == "skip":
        return []
    if not lake.config.local and lake_commit is None:
        raise PipelineError("refusing to export: the lake was not committed")
    url = lake.run.settings.database_url
    if not url:
        raise PipelineError("PIPELINE_DATABASE_URL is not set")
    current = latest(read_silver(lake.run.root))
    plans = neon.export(lambda: connect(url), current, dry_run=mode == "dry-run")
    lines = [p.summary() for p in plans]
    try:
        tables = export_gold(lambda: connect(url), lake.run.root, dry_run=mode == "dry-run")
        lines += [t.summary() for t in tables]
    except TablesMissing as error:
        lines.append(f"**Gold tables skipped**: {error}")
    return lines


ASSETS = [
    lake,
    backfill,
    worldbank,
    fx,
    bps,
    bps_cpi,
    bi_rate,
    jisdor,
    food_prices,
    manual,
    news,
    silver,
    press_releases,
    gold,
    lake_commit,
    neon_export,
]
defs = dg.Definitions(assets=ASSETS)


def connect(url: str) -> Any:
    import psycopg

    try:
        return psycopg.connect(url, connect_timeout=30)
    except psycopg.Error as error:
        # psycopg can echo the connection string, password included: report the type only.
        raise PipelineError(f"cannot connect to Neon ({type(error).__name__})") from None


def _read_neon_fx(settings: Settings) -> list[tuple[datetime, float, str | None]]:
    if not settings.database_url:
        raise PipelineError("PIPELINE_DATABASE_URL is not set (needed to import the FX history)")
    with connect(settings.database_url) as conn, conn.cursor() as cur:
        cur.execute('SELECT "date", rate, source FROM "ExchangeRate" WHERE currency = %s', ["USD"])
        return [(d, float(r), s) for d, r, s in cur.fetchall()]
