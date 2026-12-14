"""Bitemporal invariants (TEORI.md DB-1, DE-4) and the append-only rule (PLAN §6.3 rule 6)."""

from __future__ import annotations

import polars as pl
import pytest

from i360_pipeline.lake import check_append_only, check_invariants
from lake_factories import T0, T1, T2, silver, version

VALID = silver(version(2.5, T0, T1), version(2.6, T1, T2), version(2.7, T2))


def rules(table):
    return sorted({v.rule for v in check_invariants(table)})


def test_valid_chain_has_no_violations():
    assert check_invariants(VALID) == []


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        # two open versions; the earlier one is also followed by a later one
        (silver(version(2.5, T0), version(2.6, T1)), ["broken_chain", "multiple_open_versions"]),
        # gap between T1 and T2
        (silver(version(2.5, T0, T1), version(2.6, T2)), ["broken_chain"]),
        # overlap: first version ends after the second starts
        (silver(version(2.5, T0, T2), version(2.6, T1)), ["broken_chain"]),
        # open version followed by a closed later one (NULL <> x would miss this)
        (silver(version(2.5, T0), version(2.6, T1, T2)), ["broken_chain"]),
        # empty interval
        (silver(version(2.5, T1, T1)), ["empty_interval"]),
        # the same version twice
        (
            silver(version(2.5, T0, T1), version(2.5, T0, T1), version(2.6, T1)),
            ["broken_chain", "duplicate_version"],
        ),
    ],
)
def test_broken_tables_are_detected(table, expected):
    assert rules(table) == expected


def test_versions_of_different_keys_do_not_interact():
    other = version(9.9, T0, series_id="other.series")
    assert check_invariants(pl.concat([VALID, silver(other)])) == []


def test_append_only_allows_new_versions_and_closing_the_open_one():
    old = silver(version(2.5, T0, T1), version(2.6, T1))
    new = silver(version(2.5, T0, T1), version(2.6, T1, T2), version(2.7, T2))
    assert check_append_only(old, new) == []


@pytest.mark.parametrize(
    ("new", "rule"),
    [
        (silver(version(2.6, T1)), "row_deleted"),
        (silver(version(9.9, T0, T1), version(2.6, T1)), "row_modified"),  # value edited
        (silver(version(2.5, T0, T2), version(2.6, T1)), "row_modified"),  # closed interval moved
        (silver(version(2.5, T0, T1), version(2.6, T1, source="manual")), "row_modified"),
    ],
)
def test_append_only_rejects_deletes_and_edits(new, rule):
    old = silver(version(2.5, T0, T1), version(2.6, T1))
    assert [v.rule for v in check_append_only(old, new)] == [rule]
