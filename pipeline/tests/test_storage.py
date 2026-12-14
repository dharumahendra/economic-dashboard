"""Bronze and Silver storage on disk."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from i360_pipeline.lake import (
    BronzeConflictError,
    SilverWriteError,
    bronze_ref,
    read_bronze,
    read_silver,
    write_bronze,
    write_silver,
)
from lake_factories import T0, T1, T2, silver, version

WIB = timezone(timedelta(hours=7))


# --- Bronze -------------------------------------------------------------------------------------


def test_bronze_path_uses_the_utc_date():
    fetched_at = datetime(2026, 12, 15, 2, 0, tzinfo=WIB)  # 2026-12-14 19:00 UTC
    ref = bronze_ref("worldbank", fetched_at=fetched_at, run_id="2026-12-14", ext="json")
    assert ref == "bronze/worldbank/2026/12/14/2026-12-14.json"


def test_bronze_write_is_immutable_and_idempotent(tmp_path):
    kwargs = {"fetched_at": T0, "run_id": "r1", "ext": "json"}
    ref = write_bronze(tmp_path, "bps", b'{"a": 1}', **kwargs)

    assert write_bronze(tmp_path, "bps", b'{"a": 1}', **kwargs) == ref
    with pytest.raises(BronzeConflictError):
        write_bronze(tmp_path, "bps", b'{"a": 2}', **kwargs)
    assert read_bronze(tmp_path, ref) == b'{"a": 1}'
    assert not list(tmp_path.rglob("*.tmp"))


@pytest.mark.parametrize(
    ("source", "run_id", "ext", "fetched_at"),
    [
        ("../etc", "r1", "json", T0),
        ("bps", "a/b", "json", T0),
        ("bps", "r1", "js on", T0),
        ("bps", "r1", "json", datetime(2026, 1, 1)),  # naive
    ],
)
def test_bronze_rejects_unsafe_names_and_naive_times(source, run_id, ext, fetched_at):
    with pytest.raises(ValueError):
        bronze_ref(source, fetched_at=fetched_at, run_id=run_id, ext=ext)


@pytest.mark.parametrize("ref", ["../secret.txt", "/etc/passwd", "silver/x.parquet", ""])
def test_read_bronze_only_reads_bronze(tmp_path, ref):
    with pytest.raises(ValueError):
        read_bronze(tmp_path, ref)


# --- Silver -------------------------------------------------------------------------------------

TABLE = silver(
    version(2.5, T0, T1),
    version(2.6, T1),
    version(5.0, T0, series_id="manual.gdp", source="manual"),
)


def test_silver_round_trip_with_one_file_per_source(tmp_path):
    written = write_silver(tmp_path, TABLE)

    assert sorted(p.parent.name for p in written) == ["source=manual", "source=worldbank"]
    assert read_silver(tmp_path).equals(TABLE.sort(["series_id", "period_start", "known_from"]))


def test_unchanged_partitions_are_not_rewritten(tmp_path):
    write_silver(tmp_path, TABLE)
    grown = silver(*TABLE.iter_rows(named=True), version(7.0, T2, series_id="wb.gdp"))

    assert write_silver(tmp_path, TABLE) == []
    assert [p.parent.name for p in write_silver(tmp_path, grown)] == ["source=worldbank"]


def test_invalid_table_is_not_written(tmp_path):
    broken = silver(version(2.5, T0), version(2.6, T1))  # two open versions

    with pytest.raises(SilverWriteError, match="multiple_open_versions"):
        write_silver(tmp_path, broken)
    assert not list(tmp_path.rglob("*"))


def test_editing_or_dropping_stored_versions_is_refused(tmp_path):
    write_silver(tmp_path, TABLE)
    edited = silver(version(9.9, T0, T1), version(2.6, T1))  # value changed, manual source dropped

    with pytest.raises(SilverWriteError) as error:
        write_silver(tmp_path, edited)

    assert {v.rule for v in error.value.violations} == {"row_modified", "row_deleted"}
    assert read_silver(tmp_path).equals(TABLE.sort(["series_id", "period_start", "known_from"]))


def test_timestamps_survive_parquet_as_utc(tmp_path):
    write_silver(tmp_path, TABLE)
    stored = read_silver(tmp_path)
    assert stored["known_from"].dtype.time_zone == "UTC"
    assert stored.filter(stored["value"] == 2.5)["known_until"].item() == T1.astimezone(UTC)
