"""Pipeline steps (PLAN §4.4): fetch each source into Bronze, check, merge into Silver.

The steps are plain functions so they can be tested without Dagster; `assets.py` wires them into
the daily Dagster job. A failing source is isolated: its error is recorded, its Bronze files stay
stored, and the other sources carry on.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path

import polars as pl

from i360_pipeline import catalog
from i360_pipeline.contracts.quality import (
    Finding,
    check_batch,
    completeness_findings,
    day_count_findings,
    freshness_findings,
    spike_findings,
)
from i360_pipeline.http import FetchError, Http
from i360_pipeline.lake import (
    BronzeFile,
    MergeError,
    latest,
    merge,
    read_silver,
    read_silver_year,
    scan_silver_years,
    write_bronze,
    write_silver,
    write_silver_year,
)
from i360_pipeline.lake.schema import MANUAL_SOURCE, YEARLY_SOURCES
from i360_pipeline.regions import NATIONAL
from i360_pipeline.sources import (
    ParseError,
    bi,
    bi_press,
    bps,
    bps_cpi,
    fx,
    manual,
    news,
    pihps,
    worldbank,
)
from i360_pipeline.sources.aspnet import Page, date_filter_form

SERIES_FILE = Path("silver", "series", "data.parquet")


@dataclass(frozen=True)
class Settings:
    lake_repo: str | None
    bps_api_key: str | None
    exchangerate_api_key: str | None
    database_url: str | None

    @classmethod
    def from_env(cls) -> Settings:
        def env(name: str) -> str | None:
            return os.environ.get(name) or None

        return cls(
            lake_repo=env("HF_LAKE_REPO"),
            bps_api_key=env("BPS_API_KEY"),
            exchangerate_api_key=env("EXCHANGERATE_API_KEY"),
            database_url=env("PIPELINE_DATABASE_URL"),
        )


@dataclass
class Run:
    root: Path
    run_id: str
    settings: Settings
    http: Http = field(default_factory=Http)
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)

    def fetch(
        self,
        bronze_source: str,
        url: str,
        *,
        label: str,
        ext: str,
        data: bytes | None = None,
        pause: float | None = None,
        timeout: float | None = None,
        backoff: tuple[float, ...] | None = None,
    ) -> tuple[bytes, BronzeFile]:
        payload = self.http.get(
            url, label=label, data=data, pause=pause, timeout=timeout, backoff=backoff
        )
        return payload, self.store(bronze_source, payload, ext=ext)

    def store(self, bronze_source: str, payload: bytes, *, ext: str) -> BronzeFile:
        return write_bronze(
            self.root, bronze_source, payload, fetched_at=self.clock(), run_id=self.run_id, ext=ext
        )


@dataclass(frozen=True)
class Batch:
    source: str
    incoming: pl.DataFrame
    known_at: datetime
    known_at_estimated: bool = False


@dataclass
class SourceResult:
    name: str
    batches: list[Batch] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    error: str | None = None


def new_run_id(now: datetime, suffix: str | None = None) -> str:
    stamp = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{suffix}" if suffix else stamp


def _guard(name: str, body: Callable[[SourceResult], None]) -> SourceResult:
    result = SourceResult(name)
    try:
        body(result)
    except (FetchError, ParseError, OSError) as error:
        result.error = f"{type(error).__name__}: {error}"
        result.batches.clear()
    return result


# --- sources -------------------------------------------------------------------------------------


def ingest_worldbank_archive(run: Run) -> SourceResult:
    """Every archived WDI release, dated by its month (one-time backfill, before current runs)."""

    def body(result: SourceResult) -> None:
        payload, _ = run.fetch(
            "worldbank", worldbank.versions_url(), label="worldbank versions", ext="json"
        )
        versions = worldbank.parse_versions(payload)
        releases: dict[str, list[pl.DataFrame]] = {version: [] for version in versions}
        for indicator in worldbank.INDICATORS:
            payload, ref = run.fetch(
                "worldbank",
                worldbank.archive_url(indicator),
                label=f"worldbank archive {indicator}",
                ext="json",
                timeout=worldbank.ARCHIVE_TIMEOUT,
            )
            archive = worldbank.parse_archive(payload, ref.ref)
            if set(archive) != set(versions):
                raise ParseError(
                    f"worldbank archive {indicator}: {len(archive)} releases, "
                    f"expected {len(versions)}"
                )
            for version, rows in archive.items():
                releases[version].append(rows)
        for version, parts in releases.items():
            known_at = worldbank.version_date(version)
            result.batches.append(Batch(worldbank.SOURCE, pl.concat(parts), known_at, True))

    return _guard("worldbank_archive", body)


def ingest_worldbank(run: Run) -> SourceResult:
    """The current WDI values (latest release)."""

    def body(result: SourceResult) -> None:
        for indicator in worldbank.INDICATORS:
            payload, ref = run.fetch(
                "worldbank",
                worldbank.current_url(indicator),
                label=f"worldbank {indicator}",
                ext="json",
                timeout=worldbank.CURRENT_TIMEOUT,
                backoff=worldbank.CURRENT_BACKOFF,
            )
            rows = worldbank.parse_current(payload, ref.ref)
            result.batches.append(Batch(worldbank.SOURCE, rows, ref.fetched_at))

    return _guard("worldbank", body)


def ingest_fx(run: Run) -> SourceResult:
    """Today's USD/IDR from ExchangeRate-API, then Frankfurter for the days the pipeline missed."""

    def body(result: SourceResult) -> None:
        known = fx.known_days(latest(read_silver(run.root)))
        if run.settings.exchangerate_api_key:
            try:
                payload, ref = run.fetch(
                    "exchangerate_api",
                    fx.latest_url(run.settings.exchangerate_api_key),
                    label="exchangerate-api latest",
                    ext="json",
                )
                rows = fx.parse_latest(payload, ref.ref)
                result.batches.append(Batch(fx.ERAPI_SOURCE, rows, ref.fetched_at))
                known |= set(rows.get_column("period_start").to_list())
            except (FetchError, ParseError) as error:
                result.findings.append(Finding("fetch", "error", f"exchangerate-api: {error}"))
        else:
            result.findings.append(Finding("fetch", "error", "EXCHANGERATE_API_KEY is not set"))

        gap = fx.gap_days(known, run.clock().date())
        if gap:
            payload, ref = run.fetch(
                "frankfurter",
                fx.frankfurter_url(gap[0], gap[-1]),
                label="frankfurter gap",
                ext="json",
            )
            rows = fx.parse_frankfurter(payload, ref.ref, only=gap)
            result.batches.append(Batch(fx.FRANKFURTER_SOURCE, rows, ref.fetched_at))

    return _guard("fx", body)


def ingest_fx_legacy(run: Run, rows: Iterable[tuple[datetime, float, str | None]]) -> SourceResult:
    """One-time backfill: the USD/IDR history already in Neon becomes the lake's history."""

    def body(result: SourceResult) -> None:
        payload = fx.neon_legacy_payload(rows)
        ref = run.store(fx.NEON_LEGACY_BRONZE, payload, ext="json")
        parsed = fx.parse_neon_legacy(payload, ref.ref)
        for source, part in parsed.group_by("source", maintain_order=True):
            result.batches.append(Batch(str(source[0]), part, ref.fetched_at))

    return _guard("fx_legacy", body)


def ingest_bps(run: Run, years: Iterable[int]) -> SourceResult:
    def body(result: SourceResult) -> None:
        key = run.settings.bps_api_key
        if not key:
            raise ParseError("BPS_API_KEY is not set")
        for year in years:
            payload, ref = run.fetch(
                "bps",
                bps.data_url(bps.UNEMPLOYMENT_VAR, year, key),
                label=f"bps var {bps.UNEMPLOYMENT_VAR} {year}",
                ext="json",
            )
            rows = bps.parse_unemployment(payload, ref.ref)
            result.findings += completeness_findings(
                rows,
                [catalog.unemployment_series_id(c) for c in catalog.BPS_EDUCATION],
                "bps unemployment",
            )
            result.batches.append(Batch(bps.SOURCE, rows, ref.fetched_at))

    return _guard("bps", body)


def ingest_bps_cpi(run: Run) -> SourceResult:
    """Monthly CPI and inflation, as one batch known when its last table was fetched."""

    def body(result: SourceResult) -> None:
        key = run.settings.bps_api_key
        if not key:
            raise ParseError("BPS_API_KEY is not set")
        known = latest(read_silver(run.root)).filter(pl.col("source") == bps_cpi.SOURCE)
        parts: list[pl.DataFrame] = []
        fetched_at = run.clock()
        for table in bps_cpi.TABLES:
            first_import = bps_cpi.newest_month(known, table) is None
            for year in bps_cpi.years_to_fetch(known, table, run.clock().date()):
                payload, ref = run.fetch(
                    bps_cpi.BRONZE,
                    bps.data_url(table.var, year, key),
                    label=f"bps cpi var {table.var} {year}",
                    ext="json",
                )
                fetched_at = max(fetched_at, ref.fetched_at)
                parts.append(
                    bps_cpi.parse_cpi(
                        payload, table, ref.ref, ref.fetched_at, first_import=first_import
                    )
                )
        result.batches.append(Batch(bps_cpi.SOURCE, pl.concat(parts), fetched_at))

    return _guard("bps_cpi", body)


def ingest_bi(run: Run, table: bi.Table) -> SourceResult:
    """The newest rows of a BI statistic, plus its export when Silver ends before those rows."""

    def body(result: SourceResult) -> None:
        payload, ref = run.fetch(
            table.bronze, table.url, label=f"{table.bronze} page", ext="html", pause=bi.PAUSE
        )
        bi.check_access(payload)
        page = Page(payload)
        rows = bi.parse_page(page, table, ref.ref, ref.fetched_at)
        result.batches.append(Batch(bi.SOURCE, rows, ref.fetched_at))

        newest = bi.newest_day(latest(read_silver(run.root)), table)
        if newest is not None and newest >= rows.get_column("period_start").min():
            return
        start = newest or table.first_day
        payload, ref = run.fetch(
            table.bronze,
            table.url,
            label=f"{table.bronze} export",
            ext="xlsx",
            data=date_filter_form(page, start, run.clock().date(), export=True),
            pause=bi.PAUSE,
        )
        bi.check_access(payload)
        rows = bi.parse_export(payload, table, ref.ref, ref.fetched_at)
        result.batches.append(Batch(bi.SOURCE, rows, ref.fetched_at))

    return _guard(table.bronze, body)


def ingest_pihps(run: Run) -> SourceResult:
    """Food prices: the last 30 days again, then the next stretch of history.

    A failing history request only ends the history part: the recent days still count, and the next
    run continues from the oldest stored day.
    """

    def body(result: SourceResult) -> None:
        payload, _ = run.fetch(
            pihps.SOURCE,
            pihps.reference_url(),
            label="pihps reference",
            ext="json",
            pause=pihps.PAUSE,
            timeout=pihps.TIMEOUT,
        )
        bi.check_access(payload)
        pihps.check_reference(payload)

        oldest, newest = (
            scan_silver_years(run.root, pihps.SOURCE)
            .select(
                pl.col("period_start").min().alias("oldest"),
                pl.col("period_start").max().alias("newest"),
            )
            .collect()
            .row(0)
        )
        recent = pihps.recent_spans(newest, run.clock().date())
        for span in recent:
            result.batches.append(_fetch_prices(run, span, result, history=newest is None))
        for span in pihps.history_spans(oldest or recent[0].start):
            try:
                result.batches.append(_fetch_prices(run, span, result, history=True))
            except (FetchError, ParseError) as error:
                result.findings.append(
                    Finding("history", "warning", f"stopped at {span.start}: {error}")
                )
                break

    return _guard("pihps", body)


def _fetch_prices(run: Run, span: pihps.Span, result: SourceResult, *, history: bool) -> Batch:
    """Every commodity for one span, as one batch known when its last answer arrived."""
    parts: list[pl.DataFrame] = []
    unknown: set[str] = set()
    fetched_at = run.clock()
    for commodity in catalog.PIHPS_COMMODITIES:
        payload, ref = run.fetch(
            pihps.SOURCE,
            pihps.grid_url(commodity, span),
            label=f"pihps {commodity} {span.start}",
            ext="json",
            pause=pihps.PAUSE,
            timeout=pihps.TIMEOUT,
        )
        bi.check_access(payload)
        rows, places = pihps.parse_grid(
            payload, commodity, span, ref.ref, ref.fetched_at, history=history
        )
        fetched_at = max(fetched_at, ref.fetched_at)
        parts.append(rows)
        unknown |= places
    if unknown:
        # Kept in Bronze; add the place to data/pihps_regions.csv to have it in Silver.
        names = ", ".join(sorted(unknown)[:5])
        result.findings.append(
            Finding("regions", "warning", f"{len(unknown)} places without a code: {names}")
        )
    return Batch(pihps.SOURCE, pl.concat(parts), fetched_at)


def ingest_manual(run: Run, path: Path = manual.DEFAULT_PATH) -> SourceResult:
    def body(result: SourceResult) -> None:
        payload = path.read_bytes()
        ref = run.store(MANUAL_SOURCE, payload, ext="yaml")
        rows = manual.parse_overrides(payload, ref.ref, today=run.clock().date())
        if rows.height:
            result.batches.append(Batch(MANUAL_SOURCE, rows, ref.fetched_at))

    return _guard("manual", body)


@dataclass
class NewsResult:
    added: int = 0
    errors: list[str] = field(default_factory=list)


def ingest_news(run: Run) -> NewsResult:
    """Fetch every topic feed into Bronze and append unseen headlines to the news table."""
    result = NewsResult()
    table = news.read_news(run.root)
    for topic, query in news.TOPICS.items():
        try:
            payload, ref = run.fetch(
                news.SOURCE, news.feed_url(query), label=f"google news {topic}", ext="xml"
            )
            items = news.parse_feed(
                payload, topic=topic, raw_ref=ref.ref, fetched_at=ref.fetched_at
            )
        except (FetchError, ParseError, OSError) as error:
            result.errors.append(f"{topic}: {type(error).__name__}: {error}")
            continue
        table, added = news.append_news(table, items)
        result.added += added
    news.write_news(run.root, table)
    return result


@dataclass
class PressResult:
    added: int = 0
    missing: int = 0  # decisions still without a stored text
    errors: list[str] = field(default_factory=list)


def ingest_press(run: Run, limit: int = bi_press.MAX_PER_RUN) -> PressResult:
    """Fetch the press release of every decision in Silver that has no stored text yet.

    At most `limit` per run, newest first. When nothing is missing, BI is not contacted at all.
    """
    result = PressResult()
    decisions = bi.days(latest(read_silver(run.root)), bi.POLICY_RATE)
    table = bi_press.read_press(run.root)
    todo = bi_press.missing_releases(decisions, table)
    result.missing = len(todo)
    if not todo:
        return result

    try:
        url = bi.POLICY_RATE.url
        index = run.http.get(url, label="bi_press index", pause=bi.PAUSE)
        bi.check_access(index)
        page = Page(index)
        links = bi.parse_press_links(page)
        for day in todo[:limit]:
            if day in links:
                continue
            window = bi_press.search_window(decisions, day)
            form = date_filter_form(page, *window, export=False)
            found = run.http.get(url, label="bi_press search", data=form, pause=bi.PAUSE)
            bi.check_access(found)
            links |= bi.parse_press_links(Page(found))
    except (FetchError, ParseError) as error:
        result.errors.append(f"index: {type(error).__name__}: {error}")
        return result

    for day in todo[:limit]:
        if day not in links:
            result.errors.append(f"{day}: no press release link")
            continue
        try:
            payload, ref = run.fetch(
                bi_press.BRONZE, links[day], label=f"bi_press {day}", ext="html", pause=bi.PAUSE
            )
            bi.check_access(payload)
            row = bi_press.parse_release(
                payload,
                decision_date=day,
                url=links[day],
                raw_ref=ref.ref,
                fetched_at=ref.fetched_at,
            )
        except (FetchError, ParseError, OSError) as error:
            result.errors.append(f"{day}: {type(error).__name__}: {error}")
            if sum("FetchError" in e for e in result.errors) >= 3:
                break  # the site is down or refusing: stop asking, the next run continues
            continue
        table = pl.concat([table, row])
        result.added += 1
    bi_press.write_press(run.root, table)
    result.missing -= result.added
    return result


# --- merge ---------------------------------------------------------------------------------------


@dataclass
class MergeSummary:
    inserted: int = 0
    revised: int = 0
    unchanged: int = 0
    rejected: list[str] = field(default_factory=list)  # sources whose batches were not merged
    findings: dict[str, list[Finding]] = field(default_factory=dict)


def merge_results(run: Run, results: Iterable[SourceResult]) -> tuple[pl.DataFrame, MergeSummary]:
    """Check every batch, merge the accepted ones in time order, and write Silver."""
    silver = read_silver(run.root)
    summary = MergeSummary()
    accepted: list[Batch] = []
    for result in results:
        findings = summary.findings.setdefault(result.name, [])
        findings.extend(result.findings)
        if result.error:
            findings.append(Finding("fetch", "error", result.error))
            summary.rejected.append(result.name)
            continue
        checked = []
        for batch in result.batches:
            rows, batch_findings = check_batch(batch.incoming)
            findings.extend(batch_findings)
            checked.append(Batch(batch.source, rows, batch.known_at, batch.known_at_estimated))
        if any(f.is_error and f.check != "fetch" for f in findings):
            summary.rejected.append(result.name)  # the whole source waits; Bronze stays stored
            continue
        accepted.extend(checked)

    for batch in sorted(accepted, key=lambda b: b.known_at):
        if not batch.incoming.height:
            continue
        try:
            if batch.source in YEARLY_SOURCES:
                _merge_by_year(run, batch, summary)
                continue
            merged = merge(
                silver,
                batch.incoming,
                known_at=batch.known_at,
                run_id=run.run_id,
                known_at_estimated=batch.known_at_estimated,
            )
        except MergeError as error:
            summary.findings.setdefault(batch.source, []).append(
                Finding("merge", "error", str(error))
            )
            summary.rejected.append(batch.source)
            continue
        silver = merged.table
        summary.inserted += merged.inserted
        summary.revised += merged.revised
        summary.unchanged += merged.unchanged

    write_silver(run.root, silver)
    _write_catalog(run.root)
    return silver, summary


def _merge_by_year(run: Run, batch: Batch, summary: MergeSummary) -> None:
    """Merge a batch of a yearly source into the files of the years it touches."""
    by_year = batch.incoming.with_columns(year=pl.col("period_start").dt.year())
    for (year,), part in by_year.group_by("year", maintain_order=True):
        merged = merge(
            read_silver_year(run.root, batch.source, year),
            part.drop("year"),
            known_at=batch.known_at,
            run_id=run.run_id,
            known_at_estimated=batch.known_at_estimated,
        )
        write_silver_year(run.root, batch.source, year, merged.table)
        summary.inserted += merged.inserted
        summary.revised += merged.revised
        summary.unchanged += merged.unchanged


def post_merge_findings(root: Path, silver: pl.DataFrame, today: date) -> list[Finding]:
    prices = (
        scan_silver_years(root, pihps.SOURCE, [today.year - 1, today.year])
        .filter(pl.col("known_until").is_null())
        .select("series_id", "period_start", "period_end", "value")
        .collect()
    )
    national = prices.filter(pl.col("series_id").str.ends_with(f".{NATIONAL}"))
    current = pl.concat([latest(silver).select(national.columns), national])
    return [
        *spike_findings(current, since=today),
        *freshness_findings(current, today),
        *day_count_findings(prices, today, "pihps"),
    ]


def _write_catalog(root: Path) -> None:
    """Store the series catalog as the Silver `series` table, only when it changed."""
    path = root / SERIES_FILE
    table = catalog.series_table()
    if path.exists() and pl.read_parquet(path).equals(table):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    table.write_parquet(tmp)
    os.replace(tmp, path)
