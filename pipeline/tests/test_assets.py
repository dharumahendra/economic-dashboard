"""Dagster wiring: the asset graph loads, runs in the planned order, and guards the backfill."""

from __future__ import annotations

import dagster as dg
import pytest

from i360_pipeline import assets
from i360_pipeline.lake import empty_silver, merge, write_silver
from i360_pipeline.steps import Batch, Run, Settings, SourceResult
from lake_factories import T0, incoming, row


def test_definitions_load():
    dg.Definitions.validate_loadable(assets.defs)


def test_asset_graph_matches_the_daily_flow():
    graph = assets.defs.resolve_asset_graph()

    def upstream(name: str) -> set[str]:
        return {k.to_user_string() for k in graph.get(dg.AssetKey(name)).parent_keys}

    observations = {
        *("worldbank", "fx", "bps", "bps_cpi", "bi_rate", "jisdor", "food_prices", "manual"),
    }
    for source in (*observations, "news"):
        assert upstream(source) == {"lake", "backfill"}
    assert upstream("silver") == {"lake", *observations}
    assert upstream("press_releases") == {"lake", "silver"}
    assert upstream("lake_commit") == {"lake", "silver", "news", "press_releases"}
    assert upstream("neon_export") == {"lake", "silver", "lake_commit"}


def lake_handle(tmp_path, *, backfill: bool) -> assets.Lake:
    run = Run(tmp_path, "r1", Settings(None, None, None, None))
    config = assets.PipelineConfig(lake_dir=str(tmp_path), local=True, backfill=backfill)
    return assets.Lake(run, config)


def test_daily_run_refuses_an_empty_lake(tmp_path):
    with pytest.raises(assets.PipelineError, match="--backfill first"):
        assets.backfill(lake_handle(tmp_path, backfill=False))


def test_backfill_refuses_a_lake_that_has_data(tmp_path):
    write_silver(tmp_path, merge(empty_silver(), incoming(row(1.0)), known_at=T0, run_id="r").table)

    assert assets.backfill(lake_handle(tmp_path, backfill=False)) is None
    with pytest.raises(assets.PipelineError, match="empty lake"):
        assets.backfill(lake_handle(tmp_path, backfill=True))


def test_backfill_stores_nothing_when_one_source_fails(tmp_path, monkeypatch):
    good = SourceResult("bps", [Batch("worldbank", incoming(row(1.0)), T0)])
    monkeypatch.setattr(assets, "_read_neon_fx", lambda settings: [])
    monkeypatch.setattr(assets, "ingest_fx_legacy", lambda run, rows: SourceResult("fx_legacy"))
    monkeypatch.setattr(assets, "ingest_bps", lambda run, years: good)
    monkeypatch.setattr(
        assets,
        "ingest_worldbank_archive",
        lambda run: SourceResult("worldbank_archive", error="FetchError: TimeoutError"),
    )
    # Raising skips every later asset, `lake_commit` included, so the dataset stays empty.
    with pytest.raises(assets.PipelineError, match=r"nothing is stored .*TimeoutError"):
        assets.backfill(lake_handle(tmp_path, backfill=True))


def test_export_waits_for_the_lake_commit(tmp_path):
    handle = lake_handle(tmp_path, backfill=False)
    handle.config = assets.PipelineConfig(lake_dir=str(tmp_path), local=False)
    outcome = assets.SilverOutcome(assets.MergeSummary())
    with pytest.raises(assets.PipelineError, match="not committed"):
        assets.neon_export(handle, outcome, None)
