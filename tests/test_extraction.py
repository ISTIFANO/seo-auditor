"""Tests for the crawler's HTML extraction (no network)."""

from seo_auditor.config import Config
from seo_auditor.crawler import Crawler
from seo_auditor.models import Page

SAMPLE = """
<html><head>
  <title>  Home Page  </title>
  <meta name="description" content="A nice description">
  <link rel="canonical" href="https://example.com/">
  <script type="application/ld+json">
    {"@context":"https://schema.org","@type":"Organization","name":"Acme"}
  </script>
</head><body>
  <h1>Hi</h1>
  <a href="/about">About</a>
  <a href="https://external.com/x">External</a>
  <a href="mailto:x@y.com">Mail</a>
  <img src="/a.png" alt="logo">
  <img src="/b.png">
  <img src="/c.png" alt="">
</body></html>
"""


def _crawler() -> Crawler:
    cfg = Config()
    cfg.start_url = "https://example.com"
    cfg.crawl.obey_robots = False
    # Pass a dummy fetcher; we only call _extract directly.
    return Crawler(cfg, fetcher=_DummyFetcher())


class _DummyFetcher:
    def get(self, url, *, head_first=False):  # pragma: no cover
        raise AssertionError("network should not be used")

    def close(self):
        pass


def test_extract_basic_metadata():
    page = Page(url="https://example.com/", status_code=200, content_type="text/html")
    _crawler()._extract(page, SAMPLE)

    assert page.title == "Home Page"
    assert page.meta_description == "A nice description"
    assert page.canonical == "https://example.com/"
    assert page.h1_count == 1
    assert "Organization" in page.schema_types
    assert page.has_schema


def test_extract_links_split_internal_external():
    page = Page(url="https://example.com/", status_code=200, content_type="text/html")
    _crawler()._extract(page, SAMPLE)

    assert "https://example.com/about" in page.internal_links
    assert "https://external.com/x" in page.external_links
    # mailto: link is ignored entirely
    assert all("mailto" not in link for link in page.internal_links + page.external_links)


def test_extract_image_alt_states():
    page = Page(url="https://example.com/", status_code=200, content_type="text/html")
    _crawler()._extract(page, SAMPLE)

    alts = [i.alt for i in page.images]
    assert "logo" in alts          # present, non-empty
    assert None in alts            # missing attribute
    assert "" in alts              # present but empty
