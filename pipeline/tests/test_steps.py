"""Pipeline steps end to end against a fake network serving recorded responses."""

from __future__ import annotations

import json
import urllib.error
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import polars as pl
import pytest

from i360_pipeline.http import Http
from i360_pipeline.lake import as_of, latest, merge, read_silver, write_silver
from i360_pipeline.lake.schema import empty_silver
from i360_pipeline.sources import news
from i360_pipeline.steps import (
    Run,
    Settings,
    ingest_bps,
    ingest_fx,
    ingest_fx_legacy,
    ingest_manual,
    ingest_news,
    ingest_worldbank,
    ingest_worldbank_archive,
    merge_results,
)
from lake_factories import incoming, row

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
SETTINGS = Settings("someone/machine-indonesia", "bps-key", "erapi-key", None)


def fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def wb_current(indicator: str) -> bytes:
    if indicator == "NY.GDP.MKTP.KD.ZG":
        return fixture("worldbank_current_NY.GDP.MKTP.KD.ZG.json")
    record = {
        "indicator": {"id": indicator},
        "countryiso3code": "IDN",
        "date": "2025",
        "value": 1.91 if indicator == "FP.CPI.TOTL.ZG" else 1.44e12,
    }
    return json.dumps([{"page": 1, "pages": 1}, [record]]).encode()


def archive(indicator: str, versions: dict[str, float]) -> bytes:
    """Every release of one indicator: the recorded July 2016 one, shifted by `versions[id]`.

    Only real GDP growth has values; the other indicators are listed without any.
    """
    records = []
    for version, bump in versions.items():
        doc = json.loads(fixture("worldbank_archive_201607_NY.GDP.MKTP.KD.ZG.json"))
        for rec in doc["source"]["data"]:
            for var in rec["variable"]:
                if var["concept"] == "Version":
                    var["id"] = version
                if var["concept"] == "Series":
                    var["id"] = indicator
            if indicator != "NY.GDP.MKTP.KD.ZG":
                rec["value"] = None
            elif rec["value"] is not None:
                rec["value"] += bump
        records += doc["source"]["data"]
    doc["source"]["data"], doc["total"] = records, len(records)
    return json.dumps(doc).encode()


class FakeNet:
    """Serves recorded responses by URL; `fail` makes matching URLs answer with an HTTP error."""

    def __init__(self, fail: str | None = None):
        self.fail = fail
        self.urls: list[str] = []
        self.archive_versions = {"201607": 0.0, "201610": 0.5}

    def __call__(self, request, timeout):
        url = request.full_url
        self.urls.append(url)
        if self.fail and self.fail in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        if "/sources/57/version" in url:
            versions = [{"id": "201607"}, {"id": "201610"}]
            return json.dumps(
                {"source": [{"concept": [{"id": "version", "variable": versions}]}]}
            ).encode()
        if "/sources/57/" in url:
            assert "/version/all/" in url
            indicator = url.split("/series/")[1].split("/")[0]
            return archive(indicator, self.archive_versions)
        if "worldbank.org" in url:
            return wb_current(url.split("/indicator/")[1].split("?")[0])
        if "exchangerate-api.com" in url:
            return fixture("exchangerate_api_latest.json")
        if "frankfurter" in url:
            return fixture("frankfurter_2026-01.json")
        if "bps.go.id" in url:
            if "/th/125/" in url:
                return fixture("bps_1179_125.json")
            return json.dumps({"status": "OK", "data-availability": "list-not-available"}).encode()
        if "news.google.com" in url:
            return fixture("google_news_synthetic.xml")
        raise AssertionError(f"unexpected URL in test: {url}")


def make_run(root: Path, net: FakeNet, now: datetime = NOW, settings: Settings = SETTINGS) -> Run:
    http = Http(opener=net, pause=0, sleep=lambda _: None, backoff=())
    return Run(root, "r1", settings, http=http, clock=lambda: now)


def daily(run: Run):
    results = [
        ingest_worldbank(run),
        ingest_fx(run),
        ingest_bps(run, [2025]),
        ingest_manual(run),
    ]
    return merge_results(run, results)


def test_daily_run_fills_silver_from_every_source(tmp_path):
    silver, summary = daily(make_run(tmp_path, FakeNet()))

    current = latest(silver)
    counts = dict(current.group_by("source").len().iter_rows())
    assert counts == {"worldbank": 65 + 2, "exchangerate_api": 1, "bps": 6}
    assert summary.rejected == [] and summary.revised == 0
    assert (tmp_path / "silver" / "series" / "data.parquet").exists()
    for raw_ref in current["raw_ref"].unique():
        assert (tmp_path / raw_ref).exists()  # lineage back to Bronze


def test_rerunning_the_same_day_changes_nothing(tmp_path):
    daily(make_run(tmp_path, FakeNet()))
    before = read_silver(tmp_path)

    _, summary = daily(make_run(tmp_path, FakeNet(), now=NOW + timedelta(hours=1)))

    assert (summary.inserted, summary.revised) == (0, 0)
    assert read_silver(tmp_path).equals(before)


def test_a_failing_source_is_isolated(tmp_path):
    silver, summary = daily(make_run(tmp_path, FakeNet(fail="worldbank.org")))

    assert summary.rejected == ["worldbank"]
    assert "HTTP 404" in summary.findings["worldbank"][0].detail
    assert set(latest(silver)["source"]) == {"exchangerate_api", "bps"}


def test_world_bank_outlasts_a_slow_and_flaky_origin(tmp_path):
    """An uncached answer can take 100 s and the origin answers 502 for a while (Dec 2026)."""
    net, sleeps, timeouts = FakeNet(), [], []
    failures = {"FP.CPI.TOTL.ZG": 3}

    def opener(request, timeout):
        timeouts.append(timeout)
        indicator = request.full_url.split("/indicator/")[1].split("?")[0]
        if failures.get(indicator):
            failures[indicator] -= 1
            raise urllib.error.HTTPError(request.full_url, 502, "Bad Gateway", {}, None)
        return net(request, timeout)

    http = Http(opener=opener, pause=0, sleep=sleeps.append)
    result = ingest_worldbank(Run(tmp_path, "r1", SETTINGS, http=http, clock=lambda: NOW))

    assert result.error is None and len(result.batches) == 3
    assert sleeps == [30.0, 90.0, 180.0]
    assert set(timeouts) == {150.0}


def test_errors_never_contain_the_api_key(tmp_path):
    _, summary = daily(make_run(tmp_path, FakeNet(fail="v6.exchangerate-api.com")))
    details = " ".join(f.detail for fs in summary.findings.values() for f in fs)
    assert "HTTP 404" in details and "erapi-key" not in details


def test_frankfurter_fills_only_the_missed_weekdays(tmp_path):
    known = incoming(
        row(
            16_716.0,
            series_id="fx.usd_idr",
            period_start=date(2026, 1, 2),
            period_end=date(2026, 1, 2),
            source="frankfurter",
            raw_ref="bronze/f/x.json",
        )
    )
    start = merge(empty_silver(), known, known_at=NOW - timedelta(days=400), run_id="r0")
    write_silver(tmp_path, start.table)
    no_key = Settings("someone/machine-indonesia", "bps-key", None, None)
    net = FakeNet()

    result = ingest_fx(
        make_run(tmp_path, net, now=datetime(2026, 1, 7, 12, tzinfo=UTC), settings=no_key)
    )

    assert [u for u in net.urls if "frankfurter" in u] == [
        "https://api.frankfurter.dev/v1/2026-01-05..2026-01-06?base=USD&symbols=IDR"
    ]
    rows = result.batches[0].incoming
    assert rows["period_start"].to_list() == [date(2026, 1, 5), date(2026, 1, 6)]
    assert result.findings[0].detail == "EXCHANGERATE_API_KEY is not set"


def test_backfill_replays_archived_releases_for_as_of(tmp_path):
    run = make_run(tmp_path, FakeNet())
    legacy = [(datetime(2026, 2, 2), 16_700.0, "Frankfurter (Bulk History)")]

    silver, summary = merge_results(
        run, [ingest_worldbank_archive(run), ingest_fx_legacy(run, legacy)]
    )

    assert summary.rejected == []
    v1961 = silver.filter(
        (pl.col("series_id") == "wb.gdp.real_growth") & (pl.col("period_start") == date(1961, 1, 1))
    ).sort("known_from")
    july, october = datetime(2016, 7, 1, tzinfo=UTC), datetime(2016, 10, 1, tzinfo=UTC)
    assert v1961["known_from"].to_list() == [july, october]
    assert v1961["known_until"].to_list() == [october, None]
    assert v1961["known_from_estimated"].to_list() == [True, True]

    before = as_of(silver, datetime(2016, 8, 1, tzinfo=UTC))
    value = before.filter(pl.col("period_start") == date(1961, 1, 1))["value"].item()
    assert value == pytest.approx(6.10491536970619)

    fx_row = latest(silver).filter(pl.col("series_id") == "fx.usd_idr").row(0, named=True)
    assert (fx_row["source"], fx_row["known_from_estimated"]) == ("frankfurter", True)


def test_an_archive_that_lacks_a_listed_release_is_refused(tmp_path):
    net = FakeNet()
    net.archive_versions = {"201607": 0.0}
    result = ingest_worldbank_archive(make_run(tmp_path, net))
    assert "1 releases, expected 2" in result.error
    assert result.batches == []


def test_news_is_archived_once_per_headline(tmp_path):
    first = ingest_news(make_run(tmp_path, FakeNet()))
    again = ingest_news(make_run(tmp_path, FakeNet(), now=NOW + timedelta(days=1)))

    assert (first.added, again.added, first.errors) == (3 * len(news.TOPICS), 0, [])
    assert news.read_news(tmp_path).height == 3 * len(news.TOPICS)
    assert len(list((tmp_path / "bronze" / "google_news").rglob("*.xml"))) == 2
