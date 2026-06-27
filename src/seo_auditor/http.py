"""A small rate-limited HTTP client wrapper around requests.Session.

Every network request in the tool goes through Fetcher so the configured delay
(the "don't hammer my own server" rate limit) is enforced in exactly one place.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import requests


@dataclass
class FetchResult:
    url: str                 # final URL after redirects
    requested_url: str       # URL we asked for
    status_code: int
    elapsed: float           # seconds
    content_type: str
    text: str
    content_length: int
    error: str | None = None
    redirects: list[str] = field(default_factory=list)  # intermediate redirect URLs

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status_code < 300

    @property
    def redirected(self) -> bool:
        return bool(self.redirects) or (self.url != self.requested_url)


class Fetcher:
    """requests.Session + a minimum delay between calls."""

    def __init__(
        self,
        delay: float = 1.0,
        timeout: float = 15.0,
        user_agent: str = "SEO-Auditor/1.0",
    ) -> None:
        self.delay = max(0.0, float(delay))
        self.timeout = float(timeout)
        self._last_call = 0.0
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

    def _throttle(self) -> None:
        if self.delay <= 0:
            return
        wait = self.delay - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()

    def get(self, url: str, *, head_first: bool = False) -> FetchResult:
        """Fetch a URL. If head_first, try a cheap HEAD then fall back to GET."""
        self._throttle()
        if head_first:
            result = self._request("HEAD", url, stream=True)
            # Some servers don't implement HEAD properly — retry with GET.
            if result.error or result.status_code in (403, 405, 501):
                self._throttle()
                result = self._request("GET", url)
            return result
        return self._request("GET", url)

    def _request(self, method: str, url: str, *, stream: bool = False) -> FetchResult:
        try:
            resp = self.session.request(
                method,
                url,
                timeout=self.timeout,
                allow_redirects=True,
                stream=stream,
            )
        except requests.RequestException as exc:
            return FetchResult(
                url=url,
                requested_url=url,
                status_code=0,
                elapsed=0.0,
                content_type="",
                text="",
                content_length=0,
                error=type(exc).__name__ + ": " + str(exc),
            )

        content_type = resp.headers.get("Content-Type", "").lower()
        text = ""
        # Only download a body for HTML GETs; HEAD has none.
        if method == "GET":
            text = resp.text
            length = len(resp.content)
        else:
            length = int(resp.headers.get("Content-Length", 0) or 0)
        return FetchResult(
            url=resp.url,
            requested_url=url,
            status_code=resp.status_code,
            elapsed=resp.elapsed.total_seconds(),
            content_type=content_type,
            text=text,
            content_length=length,
            redirects=[r.url for r in resp.history],
        )

    def close(self) -> None:
        self.session.close()
