"""HTTP fetching for source adapters: timeouts, polite pacing, retries, and safe errors.

BPS and ExchangeRate-API put the API key in the URL, so a URL must never reach a log or an
exception message. Errors name the request label and the HTTP status or error type, nothing else.
"""

from __future__ import annotations

import ssl
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import truststore

USER_AGENT = "Mozilla/5.0 (compatible; data-pipeline)"
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})

Opener = Callable[[urllib.request.Request, float], bytes]


class FetchError(RuntimeError):
    """A request failed. The message never contains the URL."""


def _urlopen(request: urllib.request.Request, timeout: float) -> bytes:
    # The OS trust store, so hosts whose chain Python's bundle lacks (bi.go.id) still verify.
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        return response.read()


@dataclass
class Http:
    timeout: float = 60.0
    backoff: tuple[float, ...] = (2.0, 8.0, 30.0)  # waits before each retry
    pause: float = 0.5  # minimum seconds between two requests, to be polite to the source
    opener: Opener = _urlopen
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    _last: float | None = field(default=None, init=False, repr=False)

    def get(
        self,
        url: str,
        *,
        label: str,
        headers: Mapping[str, str] | None = None,
        data: bytes | None = None,
        pause: float | None = None,
        timeout: float | None = None,
        backoff: tuple[float, ...] | None = None,
    ) -> bytes:
        """GET `url` and return the body. `label` names the request in errors instead of the URL.

        With `data` (an encoded form) the request is a POST; only use it for forms that read data,
        because it is retried like a GET. `pause` overrides the pacing, `timeout` the waiting
        time and `backoff` the waits before each retry, for a slower or flakier source.
        """
        request = urllib.request.Request(
            url, data=data, headers={"User-Agent": USER_AGENT, "Accept": "*/*", **(headers or {})}
        )
        waits = self.backoff if backoff is None else backoff
        failure = "no attempt"
        for attempt in range(len(waits) + 1):
            if attempt:
                self.sleep(waits[attempt - 1])
            self._wait_turn(self.pause if pause is None else pause)
            try:
                return self.opener(request, self.timeout if timeout is None else timeout)
            except urllib.error.HTTPError as error:
                # Cloudflare's request id lets the source's operators find the failed request.
                ray = error.headers.get("CF-Ray") if error.headers else None
                failure = f"HTTP {error.code}" + (f" (cf-ray {ray})" if ray else "")
                if error.code not in RETRY_STATUS:
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                failure = type(error).__name__
            finally:
                self._last = self.clock()
        raise FetchError(f"{label}: {failure}")

    def _wait_turn(self, pause: float) -> None:
        if self._last is not None:
            remaining = pause - (self.clock() - self._last)
            if remaining > 0:
                self.sleep(remaining)
