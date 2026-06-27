"""Shared pytest fixtures and a fake (offline) fetcher."""

from __future__ import annotations

import pytest

from seo_auditor.config import Config
from seo_auditor.http import FetchResult
from seo_auditor.models import AuditReport, ImageRef, Page


class FakeFetcher:
    """Stands in for http.Fetcher in tests — serves canned responses, no network."""

    def __init__(self, responses: dict[str, FetchResult]) -> None:
        self.responses = responses
        self.calls: list[str] = []

    def get(self, url: str, *, head_first: bool = False) -> FetchResult:
        self.calls.append(url)
        if url in self.responses:
            return self.responses[url]
        return FetchResult(url, url, 404, 0.0, "text/html", "", 0)

    def close(self) -> None:  # pragma: no cover
        pass


def html_result(url: str, text: str = "<html></html>", status: int = 200) -> FetchResult:
    return FetchResult(url, url, status, 0.1, "text/html; charset=utf-8", text, len(text))


def text_result(url: str, text: str, status: int = 200,
                content_type: str = "text/plain") -> FetchResult:
    return FetchResult(url, url, status, 0.1, content_type, text, len(text))


@pytest.fixture
def config() -> Config:
    cfg = Config()
    cfg.start_url = "https://example.com"
    cfg.crawl.delay = 0.0
    return cfg


@pytest.fixture
def report() -> AuditReport:
    return AuditReport(domain="example.com", start_url="https://example.com")


def make_page(url: str, **kwargs) -> Page:
    page = Page(url=url, status_code=kwargs.pop("status_code", 200),
                content_type=kwargs.pop("content_type", "text/html"))
    for key, value in kwargs.items():
        setattr(page, key, value)
    return page


def img(alt):
    return ImageRef(src="/x.png", alt=alt)
