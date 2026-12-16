"""Point-in-time queries (PLAN §6.3 `as_of`, TEORI.md DB-3)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from i360_pipeline.lake import as_of, empty_silver, latest, merge
from lake_factories import T0, T1, T2, incoming, row


@pytest.fixture
def three_versions():
    table = empty_silver()
    for known_at, value in ((T0, 2.5), (T1, 2.6), (T2, 2.7)):
        table = merge(table, incoming(row(value)), known_at=known_at, run_id=f"r{value}").table
    return table


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (T0 - timedelta(seconds=1), []),  # before anything was known
        (T0, [2.5]),  # known_from is inclusive
        (T1 - timedelta(microseconds=1), [2.5]),
        (T1, [2.6]),  # known_until is exclusive: the new version takes over at T1
        (T2 + timedelta(days=365), [2.7]),
    ],
)
def test_as_of_returns_what_was_known_at_t(three_versions, t, expected):
    assert as_of(three_versions, t)["value"].to_list() == expected


def test_latest_is_the_open_version(three_versions):
    assert latest(three_versions)["value"].to_list() == [2.7]
