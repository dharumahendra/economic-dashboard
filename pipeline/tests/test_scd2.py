"""SCD2 merge rules (PLAN §6.3) and idempotence (TEORI.md DE-2)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import polars as pl
import pytest

from i360_pipeline.lake import (
    MergeError,
    check_append_only,
    check_invariants,
    empty_silver,
    latest,
    merge,
)
from lake_factories import P2024, P2025, T0, T1, T2, incoming, row


def test_new_keys_are_inserted_at_run_time():
    batch = incoming(row(2.5, period_start=P2024), row(1.9, period_start=P2025))

    result = merge(empty_silver(), batch, known_at=T0, run_id="r1")

    assert (result.inserted, result.revised, result.unchanged) == (2, 0, 0)
    table = result.table
    assert table["known_from"].to_list() == [T0, T0]
    assert table["known_until"].null_count() == 2
    assert table["ingest_run_id"].to_list() == ["r1", "r1"]
    assert not table["known_from_estimated"].any()
    assert check_invariants(table) == []


def test_merging_the_same_batch_again_changes_nothing():
    batch = incoming(row(2.5, period_start=P2024), row(1.9, period_start=P2025))
    first = merge(empty_silver(), batch, known_at=T0, run_id="r1")

    second = merge(first.table, batch, known_at=T1, run_id="r2")

    assert not second.changed
    assert second.unchanged == batch.height
    assert second.table.equals(first.table)


def test_changed_value_closes_the_old_version_and_adds_a_new_one():
    first = merge(empty_silver(), incoming(row(2.5)), known_at=T0, run_id="r1")

    second = merge(
        first.table, incoming(row(2.6, raw_ref="bronze/b.json")), known_at=T1, run_id="r2"
    )

    assert (second.inserted, second.revised, second.unchanged) == (0, 1, 0)
    old, new = second.table.iter_rows(named=True)
    assert (old["value"], old["known_from"], old["known_until"]) == (2.5, T0, T1)
    assert (new["value"], new["known_from"], new["known_until"]) == (2.6, T1, None)
    assert (new["ingest_run_id"], new["raw_ref"]) == ("r2", "bronze/b.json")
    assert check_invariants(second.table) == []
    assert check_append_only(first.table, second.table) == []


def test_differences_within_tolerance_are_not_revisions():
    first = merge(empty_silver(), incoming(row(2.5)), known_at=T0, run_id="r1")

    tiny = merge(first.table, incoming(row(2.5 + 1e-12)), known_at=T1, run_id="r2")
    real = merge(first.table, incoming(row(2.5 + 1e-6)), known_at=T1, run_id="r2")

    assert (tiny.revised, tiny.unchanged) == (0, 1)
    assert (real.revised, real.unchanged) == (1, 0)


def test_official_value_closes_a_manual_value_even_when_equal():
    manual = merge(empty_silver(), incoming(row(5.0, source="manual")), known_at=T0, run_id="r1")

    official = merge(manual.table, incoming(row(5.0, source="worldbank")), known_at=T1, run_id="r2")

    assert official.revised == 1
    assert latest(official.table)["source"].to_list() == ["worldbank"]
    assert check_invariants(official.table) == []


def test_manual_value_never_replaces_an_official_one():
    official = merge(empty_silver(), incoming(row(5.0)), known_at=T0, run_id="r1")

    manual = merge(official.table, incoming(row(9.9, source="manual")), known_at=T1, run_id="r2")

    assert (manual.revised, manual.unchanged) == (0, 1)
    assert manual.table.equals(official.table)


def test_manual_value_can_be_corrected_by_a_newer_manual_value():
    first = merge(empty_silver(), incoming(row(5.0, source="manual")), known_at=T0, run_id="r1")

    second = merge(first.table, incoming(row(5.2, source="manual")), known_at=T1, run_id="r2")

    assert second.revised == 1
    assert latest(second.table)["value"].to_list() == [5.2]


def test_backfill_keeps_its_estimated_known_from_but_revisions_do_not():
    release = datetime(2025, 7, 1, tzinfo=UTC)
    backfill = merge(
        empty_silver(),
        incoming(row(2.5, known_from=release, estimated=True)),
        known_at=T0,
        run_id="r1",
    )
    first = backfill.table.row(0, named=True)
    assert (first["known_from"], first["known_from_estimated"]) == (release, True)

    revised = merge(backfill.table, incoming(row(2.7)), known_at=T1, run_id="r2")
    new = latest(revised.table).row(0, named=True)
    assert (new["known_from"], new["known_from_estimated"]) == (T1, False)
    assert check_invariants(revised.table) == []


def test_archived_releases_flag_inserts_and_revisions_as_estimated():
    # Two archived releases, dated only to the month: both versions carry the estimate flag.
    july, january = datetime(2016, 7, 1, tzinfo=UTC), datetime(2017, 1, 1, tzinfo=UTC)
    first = merge(
        empty_silver(), incoming(row(4.79)), known_at=july, run_id="r1", known_at_estimated=True
    )
    second = merge(
        first.table, incoming(row(4.88)), known_at=january, run_id="r1", known_at_estimated=True
    )

    assert second.table["known_from"].to_list() == [july, january]
    assert second.table["known_from_estimated"].to_list() == [True, True]

    today = merge(second.table, incoming(row(4.9)), known_at=T0, run_id="r2")
    assert latest(today.table)["known_from_estimated"].to_list() == [False]


@pytest.mark.parametrize("known_at", [T0, T0 - timedelta(seconds=1)])
def test_revision_cannot_start_at_or_before_the_version_it_closes(known_at):
    first = merge(empty_silver(), incoming(row(2.5)), known_at=T0, run_id="r1")

    with pytest.raises(MergeError, match="at or before"):
        merge(first.table, incoming(row(2.6)), known_at=known_at, run_id="r2")


def test_duplicate_keys_in_one_batch_are_rejected():
    with pytest.raises(MergeError, match="duplicate"):
        merge(empty_silver(), incoming(row(1.0), row(2.0)), known_at=T0, run_id="r1")


def test_known_from_after_the_run_time_is_rejected():
    batch = incoming(row(1.0, known_from=T2, estimated=True))
    with pytest.raises(MergeError, match="after known_at"):
        merge(empty_silver(), batch, known_at=T1, run_id="r1")


def test_naive_run_time_is_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        merge(empty_silver(), incoming(row(1.0)), known_at=datetime(2026, 1, 1), run_id="r1")


@pytest.mark.parametrize(
    ("batch", "message"),
    [
        (incoming(row(1.0)).drop("value"), "missing incoming columns"),
        (incoming(row(1.0)).with_columns(pl.lit(None, dtype=pl.Float64).alias("value")), "null"),
        (incoming(row(float("nan"))), "NaN"),
        (incoming(row(1.0, estimated=True)), "requires known_from"),
    ],
)
def test_invalid_batches_are_rejected(batch, message):
    with pytest.raises(ValueError, match=message):
        merge(empty_silver(), batch, known_at=T0, run_id="r1")


def test_merge_never_deletes_or_edits_existing_versions():
    table = empty_silver()
    previous = table
    for step, value in enumerate([2.5, 2.6, 2.6, 2.4, 2.4]):
        known_at = T0 + timedelta(days=step)
        table = merge(table, incoming(row(value)), known_at=known_at, run_id=f"r{step}").table
        assert check_append_only(previous, table) == []
        assert check_invariants(table) == []
        previous = table
    assert table["value"].to_list() == [2.5, 2.6, 2.4]
