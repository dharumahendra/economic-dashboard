"""HTTP helper: retries, pacing, and errors that never show the URL (it can hold an API key)."""

from __future__ import annotations

import urllib.error

import pytest

from i360_pipeline.http import FetchError, Http

SECRET_URL = "https://api.example/v6/SECRET-KEY/latest"


class Script:
    def __init__(self, *steps):
        self.steps = list(steps)
        self.calls = 0

    def __call__(self, request, timeout):
        self.calls += 1
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def http(opener, sleeps):
    return Http(opener=opener, sleep=sleeps.append, pause=0, backoff=(1.0, 2.0))


def http_error(code):
    return urllib.error.HTTPError(SECRET_URL, code, "x", {}, None)


def test_retries_transient_errors_with_backoff():
    sleeps: list[float] = []
    opener = Script(http_error(503), urllib.error.URLError("down"), b"ok")

    assert http(opener, sleeps).get(SECRET_URL, label="erapi") == b"ok"
    assert (opener.calls, sleeps) == (3, [1.0, 2.0])


def test_client_errors_are_not_retried_and_hide_the_url():
    sleeps: list[float] = []
    opener = Script(http_error(403))

    with pytest.raises(FetchError) as caught:
        http(opener, sleeps).get(SECRET_URL, label="erapi")

    assert str(caught.value) == "erapi: HTTP 403"
    assert "SECRET" not in repr(caught.value) and caught.value.__cause__ is None
    assert opener.calls == 1


def test_a_source_can_ask_for_its_own_retry_waits():
    sleeps: list[float] = []
    opener = Script(http_error(502), http_error(502), b"ok")

    assert http(opener, sleeps).get(SECRET_URL, label="wb", backoff=(30.0, 90.0)) == b"ok"
    assert sleeps == [30.0, 90.0]


def test_the_cloudflare_request_id_is_kept_in_the_error():
    error = urllib.error.HTTPError(SECRET_URL, 502, "x", {"CF-Ray": "a6be661e0997323e-DFW"}, None)
    with pytest.raises(FetchError) as caught:
        http(Script(error, error, error), []).get(SECRET_URL, label="wb")

    assert str(caught.value) == "wb: HTTP 502 (cf-ray a6be661e0997323e-DFW)"


def test_gives_up_after_the_last_retry():
    opener = Script(http_error(500), http_error(502), TimeoutError())
    with pytest.raises(FetchError, match="erapi: TimeoutError"):
        http(opener, []).get(SECRET_URL, label="erapi")


def test_requests_are_spaced_by_the_pause():
    sleeps: list[float] = []
    clock = iter([0.0, 0.1, 0.1, 5.0]).__next__
    client = Http(opener=Script(b"a", b"b"), sleep=sleeps.append, pause=0.5, clock=clock)

    client.get("https://a.example/1", label="a")
    client.get("https://a.example/2", label="b")

    assert sleeps == [pytest.approx(0.4)]


def test_form_data_is_posted_and_a_source_can_ask_for_a_longer_pause():
    seen, sleeps, now = [], [], [100.0]

    def opener(request, timeout):
        seen.append((request.get_method(), request.data))
        return b"ok"

    client = Http(opener=opener, sleep=sleeps.append, pause=0.5, clock=lambda: now[0])
    client.get(SECRET_URL, label="page")
    client.get(SECRET_URL, label="form", data=b"a=1", pause=2.0)

    assert seen == [("GET", None), ("POST", b"a=1")]
    assert sleeps == [2.0]
