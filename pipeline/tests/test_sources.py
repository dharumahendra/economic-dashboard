"""Source parsers on recorded responses (PLAN §8.4: every parser is tested on a real response)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from i360_pipeline import catalog
from i360_pipeline.sources import ParseError, bps, fx, manual, news, worldbank

FIXTURES = Path(__file__).parent / "fixtures"
REF = "bronze/x/2026/12/14/r1-00000000.json"


def fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


# --- World Bank ----------------------------------------------------------------------------------


def test_worldbank_current_skips_missing_years_and_keeps_the_rest():
    rows = worldbank.parse_current(fixture("worldbank_current_NY.GDP.MKTP.KD.ZG.json"), REF)

    assert set(rows["series_id"]) == {"wb.gdp.real_growth"}
    assert rows.height == 65  # 1960 has no value
    y2025 = rows.filter(rows["period_start"] == date(2025, 1, 1)).row(0, named=True)
    assert y2025["period_end"] == date(2025, 12, 31)
    assert y2025["value"] == pytest.approx(5.10808904438025)
    assert y2025["raw_ref"] == REF
    assert rows["known_from"].null_count() == rows.height  # the merge uses the fetch time


def test_worldbank_error_envelope_is_a_parse_error():
    payload = json.dumps([{"message": [{"id": "120", "key": "Invalid value"}]}]).encode()
    with pytest.raises(ParseError, match="120"):
        worldbank.parse_current(payload, REF)


def test_worldbank_archive_versions_are_sorted_month_ids():
    versions = worldbank.parse_versions(fixture("worldbank_archive_versions.json"))

    assert versions[0] == "198904"
    assert versions == sorted(versions)
    assert len(versions) == 144
    assert worldbank.version_date("201607") == datetime(2016, 7, 1, tzinfo=UTC)
    with pytest.raises(ParseError):
        worldbank.version_date("201613")


def test_worldbank_archive_release_parses_its_own_vintage():
    payload = fixture("worldbank_archive_201607_NY.GDP.MKTP.KD.ZG.json")

    releases = worldbank.parse_archive(payload, REF)
    rows = releases["201607"]

    assert list(releases) == ["201607"]
    assert set(rows["series_id"]) == {"wb.gdp.real_growth"}
    assert rows["period_start"].max() == date(2015, 1, 1)  # the July 2016 release ends at 2015
    assert rows.filter(rows["period_start"] == date(1961, 1, 1))["value"].to_list() == [
        pytest.approx(6.10491536970619)
    ]


def test_worldbank_archive_release_without_values_is_empty():
    doc = json.loads(fixture("worldbank_archive_201607_NY.GDP.MKTP.KD.ZG.json"))
    for record in doc["source"]["data"]:
        record["value"] = None
    releases = worldbank.parse_archive(json.dumps(doc).encode(), REF)
    assert releases["201607"].height == 0


def test_worldbank_archive_that_is_cut_short_or_an_error_is_refused():
    doc = json.loads(fixture("worldbank_archive_201607_NY.GDP.MKTP.KD.ZG.json"))
    doc["source"]["data"].pop()
    with pytest.raises(ParseError, match="records"):
        worldbank.parse_archive(json.dumps(doc).encode(), REF)
    with pytest.raises(ParseError, match="API error 175"):
        worldbank.parse_archive(
            json.dumps([{"message": [{"id": "175", "key": "No data"}]}]).encode(), REF
        )
    with pytest.raises(ParseError, match="not JSON"):  # the API sends some errors as XML
        worldbank.parse_archive(b'<?xml version="1.0"?><wb:error/>', REF)


# --- FX ------------------------------------------------------------------------------------------


def test_exchangerate_api_rate_is_dated_by_its_update_day():
    rows = fx.parse_latest(fixture("exchangerate_api_latest.json"), REF)

    assert rows.to_dicts()[0] | {"raw_ref": REF} == {
        "series_id": "fx.usd_idr",
        "period_start": date(2026, 12, 14),
        "period_end": date(2026, 12, 14),
        "value": 18413.6786,
        "source": "exchangerate_api",
        "raw_ref": REF,
        "known_from": None,
        "known_from_estimated": False,
    }


def test_exchangerate_api_error_names_the_error_type_only():
    payload = json.dumps({"result": "error", "error-type": "invalid-key"}).encode()
    with pytest.raises(ParseError, match="invalid-key"):
        fx.parse_latest(payload, REF)


def test_frankfurter_keeps_only_the_requested_days():
    wanted = [date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 1)]  # 1 Jan has no ECB rate

    rows = fx.parse_frankfurter(fixture("frankfurter_2026-01.json"), REF, only=wanted)

    assert rows["period_start"].to_list() == [date(2026, 1, 5), date(2026, 1, 6)]
    assert rows["value"].to_list() == [16740.0, 16770.0]
    assert set(rows["source"]) == {"frankfurter"}


@pytest.mark.parametrize(
    ("known", "today", "expected"),
    [
        ([], date(2026, 12, 14), []),  # nothing known: history comes from the backfill
        ([date(2026, 12, 13)], date(2026, 12, 14), []),
        ([date(2026, 12, 14)], date(2026, 12, 14), []),  # only today known: nothing before it
        # last known Wed 9 Dec; Sat/Sun are skipped
        (
            [date(2026, 12, 9)],
            date(2026, 12, 15),
            [date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 14)],
        ),
        # a hole further back (a holiday) is not retried
        ([date(2026, 12, 1), date(2026, 12, 3), date(2026, 12, 14)], date(2026, 12, 15), []),
    ],
)
def test_gap_days(known, today, expected):
    assert fx.gap_days(known, today) == expected


def test_neon_legacy_history_prefers_exchangerate_api_and_dates_known_from():
    payload = fx.neon_legacy_payload(
        [
            (datetime(2026, 2, 2), 16700.0, "Frankfurter (Bulk History)"),
            (datetime(2026, 2, 3), 16750.0, "Frankfurter (Bulk History)"),
            (datetime(2026, 2, 3, 13, 5), 16803.9, "Exchange Rate API"),
            (datetime(2026, 2, 4, 9, 0), 16810.0, "Exchangerate API"),
        ]
    )

    rows = fx.parse_neon_legacy(payload, REF).to_dicts()

    assert [(r["period_start"], r["value"], r["source"]) for r in rows] == [
        (date(2026, 2, 2), 16700.0, "frankfurter"),
        (date(2026, 2, 3), 16803.9, "exchangerate_api"),
        (date(2026, 2, 4), 16810.0, "exchangerate_api"),
    ]
    # Frankfurter: start of the next day, estimated. ExchangeRate-API: the real fetch time.
    assert (rows[0]["known_from"], rows[0]["known_from_estimated"]) == (
        datetime(2026, 2, 3, tzinfo=UTC),
        True,
    )
    assert (rows[1]["known_from"], rows[1]["known_from_estimated"]) == (
        datetime(2026, 2, 3, 13, 5, tzinfo=UTC),
        False,
    )


def test_neon_legacy_rejects_an_unknown_source():
    payload = fx.neon_legacy_payload([(datetime(2026, 2, 2), 1.0, "somewhere")])
    with pytest.raises(ParseError, match="somewhere"):
        fx.parse_neon_legacy(payload, REF)


# --- BPS -----------------------------------------------------------------------------------------


def test_bps_unemployment_by_education():
    rows = bps.parse_unemployment(fixture("bps_1179_125.json"), REF)

    by_series = dict(zip(rows["series_id"], rows["value"], strict=True))
    assert by_series == {
        "bps.unemployment.education.1": 2.3,
        "bps.unemployment.education.2": 3.8,
        "bps.unemployment.education.3": 6.88,
        "bps.unemployment.education.4": 8.63,
        "bps.unemployment.education.5": 4.31,
        "bps.unemployment.education.6": 5.39,
    }
    assert set(rows["period_start"]) == {date(2025, 1, 1)}


def test_bps_missing_value_is_skipped_not_zero():
    doc = json.loads(fixture("bps_1179_125.json"))
    del doc["datacontent"]["2117901250"]

    rows = bps.parse_unemployment(json.dumps(doc).encode(), REF)

    assert rows.height == 5
    assert "bps.unemployment.education.2" not in rows["series_id"].to_list()


def test_bps_relabelled_education_code_breaks_the_contract():
    doc = json.loads(fixture("bps_1179_125.json"))
    doc["vervar"][1]["label"] = "SMP/sederajat"

    with pytest.raises(ParseError, match="code 2"):
        bps.parse_unemployment(json.dumps(doc).encode(), REF)


def test_bps_year_not_available_is_empty():
    payload = json.dumps({"status": "OK", "data-availability": "list-not-available"}).encode()
    assert bps.parse_unemployment(payload, REF).height == 0


# --- manual --------------------------------------------------------------------------------------

TODAY = date(2026, 12, 14)


def manual_yaml(**entry) -> bytes:
    base = {
        "series_id": "bps.cpi.inflation.dec_yoy",
        "period": 2026,
        "value": 2.5,
        "publisher": "BPS",
        "document": "BRS IHK Desember",
        "released": date(2026, 12, 1),
    }
    import yaml

    return yaml.safe_dump({"overrides": [base | entry]}).encode()


def test_shipped_manual_overrides_file_is_valid():
    rows = manual.parse_overrides(manual.DEFAULT_PATH.read_bytes(), REF, today=TODAY)
    assert rows.height == 0


def test_manual_entry_is_known_from_its_release_day():
    row = manual.parse_overrides(manual_yaml(), REF, today=TODAY).row(0, named=True)

    assert (row["series_id"], row["period_start"], row["value"]) == (
        "bps.cpi.inflation.dec_yoy",
        date(2026, 1, 1),
        2.5,
    )
    assert (row["source"], row["known_from"], row["known_from_estimated"]) == (
        "manual",
        datetime(2026, 12, 1, tzinfo=UTC),
        True,
    )


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"document": ""}, "missing"),
        ({"released": None}, "missing"),
        ({"released": date(2026, 12, 15)}, "released"),
        ({"series_id": "bps.unemployment.education.1"}, "does not accept"),
        ({"series_id": "nope"}, "does not accept"),
        ({"period": date(2026, 1, 1)}, "period"),
        ({"value": "2,5"}, "number"),
    ],
)
def test_manual_entry_must_be_complete_and_allowed(entry, message):
    with pytest.raises(ParseError, match=message):
        manual.parse_overrides(manual_yaml(**entry), REF, today=TODAY)


# --- news ----------------------------------------------------------------------------------------

SEEN = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def test_news_feed_items_are_deduplicated_and_titles_stripped():
    items = news.parse_feed(
        fixture("google_news_synthetic.xml"), topic="inflation", raw_ref=REF, fetched_at=SEEN
    )

    assert items["guid"].to_list() == ["AAA111", "BBB222", "CCC333"]
    assert items["title"].to_list() == [
        "Contoh judul pertama tentang inflasi",
        "Judul kedua - dengan tanda hubung",
        "Judul tanpa sumber",
    ]
    assert items["publisher"].to_list() == ["Media Contoh", "Portal Lain", None]
    assert items["published_at"].to_list()[1] == datetime(2026, 12, 11, 10, tzinfo=UTC)
    assert items["published_at"].to_list()[2] is None
    assert set(items["first_seen_at"]) == {SEEN}


def test_news_feed_with_a_dtd_is_refused():
    payload = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><rss><channel/></rss>'
    with pytest.raises(ParseError, match="DTD"):
        news.parse_feed(payload, topic="t", raw_ref=REF, fetched_at=SEEN)


def test_news_archive_keeps_the_first_sighting_and_never_changes_rows(tmp_path):
    payload = fixture("google_news_synthetic.xml")
    first = news.parse_feed(payload, topic="inflation", raw_ref=REF, fetched_at=SEEN)
    later = news.parse_feed(
        payload, topic="inflation", raw_ref="bronze/y.xml", fetched_at=SEEN.replace(day=15)
    )

    table, added = news.append_news(news.read_news(tmp_path), first)
    assert added == 3 and news.write_news(tmp_path, table)

    table, added = news.append_news(news.read_news(tmp_path), later)
    assert added == 0 and not news.write_news(tmp_path, table)
    assert set(news.read_news(tmp_path)["first_seen_at"]) == {SEEN}

    with pytest.raises(ValueError, match="would change"):
        news.write_news(tmp_path, table.with_columns(title=table["title"] + "!"))


def test_every_parsed_series_is_in_the_catalog():
    ids = set(worldbank.INDICATORS.values()) | {fx.SERIES_ID}
    ids |= {catalog.unemployment_series_id(c) for c in catalog.BPS_EDUCATION}
    assert ids <= set(catalog.BY_ID)
