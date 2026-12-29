"""BI-Rate, JISDOR and RDG press releases.

`bi_*_page.html` are real pages trimmed to the form and the table; `bi_*_export.xlsx` are real
exports. The press release is synthetic: the real text is © Bank Indonesia and this repo is public.
"""

from __future__ import annotations

import io
import urllib.error
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs

import openpyxl
import polars as pl
import pytest

from i360_pipeline.contracts.quality import check_batch
from i360_pipeline.http import Http
from i360_pipeline.lake import as_of, empty_silver, latest, merge, read_silver, write_silver
from i360_pipeline.sources import ParseError, bi, bi_press
from i360_pipeline.sources.aspnet import Page, date_filter_form
from i360_pipeline.steps import Run, Settings, ingest_bi, ingest_press, merge_results

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)
REF = "bronze/bi/x"


def fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def release(filler: int = 20) -> bytes:
    paragraphs = "".join(
        f"<p>Kalimat&#160;sintetis nomor {i} untuk uji.</p>" for i in range(filler)
    )
    return f"""<html><head><title>
        BI-Rate Uji &amp; Coba </title><script>var x = "<p>bukan isi</p>";</script></head><body>
    <div id="a_ctl00_label" style='display:none'>Sumber Data</div>
    <div id="a_ctl00_field" aria-labelledby="a_ctl00_label">Departemen</div>
    <div id="a_ctl04_label" style='display:none'>Page Content</div>
    <div id="a_ctl04_field" aria-labelledby="a_ctl04_label"><p></p>
      <p><strong>No. 28/ 271 /DKom​</strong></p>
      <div>Rapat Dewan
        Gubernur memutuskan BI&#58; <b>6,25%</b>.</div>{paragraphs}</div>
    <div id="a_ctl05_label" style='display:none'>Lampiran 1</div>
    <div aria-labelledby="a_ctl05_label">lampiran</div></body></html>""".encode()


class FakeBi:
    """bi.go.id: pages on GET, the filtered page or the export on POST."""

    def __init__(self, fail: str | None = None):
        self.fail = fail
        self.calls: list[tuple[str, dict[str, list[str]] | None]] = []

    def __call__(self, request, timeout):
        url = request.full_url
        form = parse_qs(request.data.decode()) if request.data else None
        self.calls.append((url, form))
        if self.fail and self.fail in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        if "news-release" in url:
            return release()
        name = "bi_jisdor" if "jisdor" in url else "bi_rate"
        if form and form.get("__EVENTTARGET", [""])[0].endswith("$ButtonExport"):
            return fixture(f"{name}_export.xlsx")
        return fixture(f"{name}_page.html")

    def posts(self):
        return [form for _, form in self.calls if form]


def make_run(root: Path, net: FakeBi, now: datetime = NOW) -> Run:
    http = Http(opener=net, sleep=lambda _: None, backoff=())
    return Run(root, "r1", Settings(None, None, None, None), http=http, clock=lambda: now)


def field_value(form: dict[str, list[str]], suffix: str) -> str:
    return next(v[0] for k, v in form.items() if k.endswith(suffix))


# --- parsing ---


def test_policy_rate_page():
    rows = bi.parse_page(Page(fixture("bi_rate_page.html")), bi.POLICY_RATE, REF, NOW)

    assert rows.height == 10
    first = rows.row(0, named=True)
    assert (first["series_id"], first["period_start"]) == ("bi.policy_rate", date(2026, 12, 16))
    assert (first["period_end"], first["value"]) == (date(2026, 12, 16), 6.25)
    assert check_batch(rows)[1] == []


def test_jisdor_page():
    rows = bi.parse_page(Page(fixture("bi_jisdor_page.html")), bi.JISDOR, REF, NOW)
    values = dict(rows.select("period_start", "value").iter_rows())

    assert rows.height == 10
    assert values[date(2026, 12, 15)] == 18_438.0
    assert values[date(2026, 12, 2)] == 18_403.0
    assert check_batch(rows)[1] == []


def test_exports_agree_with_the_pages():
    for table, name in ((bi.POLICY_RATE, "bi_rate"), (bi.JISDOR, "bi_jisdor")):
        page = bi.parse_page(Page(fixture(f"{name}_page.html")), table, REF, NOW)
        export = bi.parse_export(fixture(f"{name}_export.xlsx"), table, REF, NOW)
        both = page.join(export, on=["series_id", "period_start"], suffix="_export")
        assert both.height == 10
        assert both["value"].to_list() == both["value_export"].to_list()


def test_policy_rate_export_holds_every_decision_since_april_2016():
    rows = bi.parse_export(fixture("bi_rate_export.xlsx"), bi.POLICY_RATE, REF, NOW)
    values = dict(rows.select("period_start", "value").iter_rows())

    assert rows.height == 131
    assert min(values) == bi.POLICY_RATE.first_day
    assert (values[date(2016, 4, 21)], values[date(2021, 2, 18)]) == (5.5, 3.5)


def test_known_from_is_exact_on_the_day_and_estimated_afterwards():
    rows = bi.parse_page(Page(fixture("bi_rate_page.html")), bi.POLICY_RATE, REF, NOW)
    known = {
        day: (stamp, estimated)
        for day, stamp, estimated in rows.select(
            "period_start", "known_from", "known_from_estimated"
        ).iter_rows()
    }
    assert known[date(2026, 12, 16)] == (None, False)  # the merge uses the fetch time
    assert known[date(2026, 11, 18)] == (datetime(2026, 11, 19, tzinfo=UTC), True)


@pytest.mark.parametrize(
    ("text", "value"),
    [("Rp 18.438,00", 18_438.0), ("9.760,00", 9_760.0), ("6,25 %", 6.25), ("6 %", 6.0)],
)
def test_parse_number(text, value):
    assert bi.parse_number(text) == value


@pytest.mark.parametrize("text", ["", "-", "18,438.00", "1.8438,00", "6,25 % p.a."])
def test_parse_number_refuses_other_formats(text):
    with pytest.raises(ParseError):
        bi.parse_number(text)


def test_parse_day():
    assert bi.parse_day("16 Desember 2026") == date(2026, 12, 16)
    assert bi.parse_day("5/20/2013 12:00:00 AM") == date(2013, 5, 20)
    for bad in ("16 December 2026", "20/5/2013", "31 Februari 2026", "2026-12-16"):
        with pytest.raises(ParseError):
            bi.parse_day(bad)


def spreadsheet(*days: str) -> bytes:
    book = openpyxl.Workbook()
    for row in (
        ["Judul"],
        ["NO", "Tanggal", "Kurs"],
        *([i, d, "9.760,00"] for i, d in enumerate(days)),
    ):
        book.active.append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_export_with_swapped_day_and_month_is_refused():
    # 11 March, 12 March, 1 April written day first read as 3 November, 3 December, 4 January.
    ok = spreadsheet("3/3/2026 12:00:00 AM", "3/4/2026 12:00:00 AM")
    assert bi.parse_export(ok, bi.JISDOR, REF, NOW).height == 2
    swapped = spreadsheet("11/3/2026", "12/3/2026", "1/4/2026")
    with pytest.raises(ParseError, match="order"):
        bi.parse_export(swapped, bi.JISDOR, REF, NOW)
    with pytest.raises(ParseError, match="future"):
        bi.parse_export(spreadsheet("12/18/2026"), bi.JISDOR, REF, NOW)


def test_an_error_page_instead_of_the_export_is_a_parse_error():
    with pytest.raises(ParseError, match="not a spreadsheet"):
        bi.parse_export(b"<html>Sesi berakhir</html>", bi.JISDOR, REF, NOW)
    with pytest.raises(ParseError, match="no data table"):
        bi.parse_page(Page(b"<html><table><tr><td>x</td></tr></table></html>"), bi.JISDOR, REF, NOW)


REFUSED = (
    b"<html><head><title>Bank Indonesia</title></head><body>The requested URL was rejected. "
    b"Your support ID is: <b>123456</b></body></html>"
)


def test_a_refusal_by_the_bi_firewall_is_named_as_such(tmp_path):
    bi.check_access(fixture("bi_rate_page.html"))
    with pytest.raises(ParseError, match=r"refused the request \(support id 123456\)"):
        bi.check_access(REFUSED)

    _, summary = ingest(make_run(tmp_path, lambda request, timeout: REFUSED))
    assert summary.rejected == ["bi_rate", "bi_jisdor"]
    for source in summary.rejected:
        assert "bi.go.id refused the request" in summary.findings[source][0].detail
    assert len(list((tmp_path / "bronze").rglob("*.html"))) == 2  # the answer stays as evidence


def test_forms_send_back_the_hidden_fields():
    page = Page(fixture("bi_rate_page.html"))
    start, end = date(2016, 4, 1), date(2016, 12, 31)

    export = parse_qs(date_filter_form(page, start, end, export=True).decode())
    search = parse_qs(date_filter_form(page, start, end, export=False).decode())

    for form in (export, search):
        assert form["__VIEWSTATE"] == [page.hidden["__VIEWSTATE"]]
        assert field_value(form, "TextBoxDateStart") == "01/04/2016"
        assert field_value(form, "TextBoxDateEnd") == "31/12/2016"
    assert export["__EVENTTARGET"][0].endswith("$ButtonExport")
    assert field_value(search, "$ButtonSearch") == "Cari"


def test_press_links_must_stay_on_the_bi_press_pages():
    links = bi.parse_press_links(Page(fixture("bi_rate_page.html")))
    assert len(links) == 10
    assert links[date(2026, 12, 16)] == (
        "https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_2827126.aspx"
    )
    for bad in (
        "https://evil.example/id/publikasi/ruang-media/news-release/x.aspx",
        "http://www.bi.go.id/id/publikasi/ruang-media/news-release/x.aspx",
        "/_layouts/15/x.aspx",
        "javascript:void(0)",
    ):
        with pytest.raises(ParseError):
            bi.press_url(bad)


def parse_release(payload: bytes) -> pl.DataFrame:
    return bi_press.parse_release(
        payload, decision_date=date(2026, 11, 18), url="u", raw_ref=REF, fetched_at=NOW
    )


def test_release_text_keeps_paragraphs_and_drops_everything_else():
    row = parse_release(release()).row(0, named=True)
    lines = row["body"].split("\n")

    assert (row["title"], row["number"]) == ("BI-Rate Uji & Coba", "28/271/DKom")
    assert lines[0] == "No. 28/ 271 /DKom"
    assert lines[1] == "Rapat Dewan Gubernur memutuskan BI: 6,25%."
    assert lines[2:] == [f"Kalimat sintetis nomor {i} untuk uji." for i in range(20)]
    assert row["known_from"] == datetime(2026, 11, 19, tzinfo=UTC)
    assert row["known_from_estimated"] is True


def test_release_without_text_is_refused():
    with pytest.raises(ParseError, match="characters"):
        parse_release(release(filler=1))
    with pytest.raises(ParseError, match="no content field"):
        parse_release(b"<html><title>x</title><body>pemeliharaan</body></html>")


def test_search_window_never_needs_paging():
    decisions = [date(2016, 1, 10) + timedelta(days=30 * i) for i in range(23)]
    for day in decisions:
        start, end = bi_press.search_window(decisions, day)
        shown = [d for d in decisions if start <= d <= end]
        assert day in shown and len(shown) <= bi.PAGE_ROWS


# --- steps ---


def ingest(run: Run):
    return merge_results(run, [ingest_bi(run, bi.POLICY_RATE), ingest_bi(run, bi.JISDOR)])


def test_first_run_fetches_the_history_and_later_runs_only_the_page(tmp_path):
    first = FakeBi()
    silver, summary = ingest(make_run(tmp_path, first))

    assert (summary.rejected, summary.revised) == ([], 0)
    assert len(bi.days(latest(silver), bi.POLICY_RATE)) == 131
    assert [
        field_value(f, s) for f, s in zip(first.posts(), ("DateStart", "From"), strict=True)
    ] == [
        "21/04/2016",
        "20/05/2013",
    ]
    for raw_ref in silver["raw_ref"].unique():
        assert (tmp_path / raw_ref).exists()

    again = FakeBi()
    _, summary = ingest(make_run(tmp_path, again, now=NOW + timedelta(days=1)))
    assert (summary.inserted, summary.revised, again.posts()) == (0, 0, [])


def test_a_gap_longer_than_the_page_is_filled_from_the_export(tmp_path):
    old = bi.parse_export(fixture("bi_jisdor_export.xlsx"), bi.JISDOR, REF, NOW).head(2)
    last_known = old["period_start"].max()
    page = bi.parse_page(Page(fixture("bi_jisdor_page.html")), bi.JISDOR, REF, NOW)
    assert last_known < page["period_start"].min()
    write_silver(tmp_path, merge(empty_silver(), old, known_at=NOW, run_id="r0").table)

    net = FakeBi()
    run = make_run(tmp_path, net, now=NOW + timedelta(hours=1))
    silver, _ = merge_results(run, [ingest_bi(run, bi.JISDOR)])

    assert field_value(net.posts()[0], "TextBoxFrom") == f"{last_known:%d/%m/%Y}"
    export = bi.parse_export(fixture("bi_jisdor_export.xlsx"), bi.JISDOR, REF, NOW)
    assert bi.days(latest(silver), bi.JISDOR) == export["period_start"].sort().to_list()


def test_as_of_does_not_see_a_decision_before_it_was_published(tmp_path):
    silver, _ = ingest(make_run(tmp_path, FakeBi()))
    on_the_day = as_of(silver, datetime(2026, 11, 18, 23, 59, tzinfo=UTC))
    next_day = as_of(silver, datetime(2026, 11, 19, tzinfo=UTC))

    assert bi.newest_day(on_the_day, bi.POLICY_RATE) == date(2026, 10, 21)
    assert bi.newest_day(next_day, bi.POLICY_RATE) == date(2026, 11, 18)


def test_one_bi_source_failing_does_not_block_the_other(tmp_path):
    silver, summary = ingest(make_run(tmp_path, FakeBi(fail="jisdor")))
    assert summary.rejected == ["bi_jisdor"]
    assert set(silver["series_id"]) == {"bi.policy_rate"}


def test_press_releases_arrive_in_batches_and_are_never_fetched_twice(tmp_path):
    ingest(make_run(tmp_path, FakeBi()))

    first = ingest_press(make_run(tmp_path, FakeBi()), limit=4)
    assert (first.added, first.missing, first.errors) == (4, 127, [])
    second = ingest_press(make_run(tmp_path, FakeBi()), limit=4)
    assert (second.added, second.missing) == (4, 123)

    stored = bi_press.read_press(tmp_path)
    assert stored["decision_date"].n_unique() == stored.height == 8
    assert stored["decision_date"].min() == date(2026, 6, 9)  # newest first
    for raw_ref in stored["raw_ref"]:
        assert (tmp_path / raw_ref).exists()


def test_older_releases_are_searched_and_a_missing_link_is_reported(tmp_path):
    ingest(make_run(tmp_path, FakeBi()))
    net = FakeBi()  # answers every search with the newest page, so older links are never found

    result = ingest_press(make_run(tmp_path, net), limit=11)

    assert (result.added, len(result.errors)) == (10, 1)
    assert "no press release link" in result.errors[0]
    assert len(net.posts()) == 1


def test_press_is_silent_when_nothing_is_missing(tmp_path):
    net = FakeBi()
    result = ingest_press(make_run(tmp_path, net))
    assert (result.added, result.missing, net.calls) == (0, 0, [])


def test_press_stops_asking_when_the_site_refuses(tmp_path):
    ingest(make_run(tmp_path, FakeBi()))
    net = FakeBi(fail="news-release")

    result = ingest_press(make_run(tmp_path, net), limit=10)

    assert (result.added, len(result.errors), result.missing) == (0, 3, 131)
    assert bi_press.read_press(tmp_path).height == 0


def test_stored_releases_cannot_be_changed(tmp_path):
    table = parse_release(release())
    assert bi_press.write_press(tmp_path, table)
    with pytest.raises(ValueError, match="would change"):
        bi_press.write_press(tmp_path, table.with_columns(body=pl.lit("lain")))
    assert read_silver(tmp_path).height == 0  # the press table is not mistaken for observations
