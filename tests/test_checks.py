"""Tests for the individual SEO checks."""

from seo_auditor.checks import images, links, performance, schema, titles
from seo_auditor.models import Severity

from .conftest import FakeFetcher, img, make_page, text_result


def _messages(report):
    return [i.message for i in report.issues]


# ── titles & meta ────────────────────────────────────────────────────────────
def test_missing_title_is_error(report, config):
    report.pages = [make_page("https://example.com/a", title=None,
                              meta_description="x" * 80)]
    titles.check(report, config)
    assert any(i.severity is Severity.ERROR and "Missing <title>" in i.message
               for i in report.issues)


def test_duplicate_titles_flagged(report, config):
    report.pages = [
        make_page("https://example.com/a", title="Same", meta_description="d" * 80),
        make_page("https://example.com/b", title="Same", meta_description="e" * 80),
    ]
    titles.check(report, config)
    assert any("Duplicate title" in m for m in _messages(report))


def test_missing_meta_description_flagged(report, config):
    report.pages = [make_page("https://example.com/a", title="A good title here",
                              meta_description=None)]
    titles.check(report, config)
    assert any("Missing meta description" in m for m in _messages(report))


# ── images ───────────────────────────────────────────────────────────────────
def test_missing_alt_is_warning(report, config):
    report.pages = [make_page("https://example.com/a",
                              images=[img("ok"), img(None), img(None)])]
    images.check(report, config)
    warnings = [i for i in report.issues if i.severity is Severity.WARNING]
    assert warnings and "2 image(s) missing" in warnings[0].message


# ── schema ───────────────────────────────────────────────────────────────────
def test_missing_schema_is_info(report, config):
    report.pages = [make_page("https://example.com/a", schema_types=[])]
    schema.check(report, config)
    assert any("No structured data" in m for m in _messages(report))


# ── performance ──────────────────────────────────────────────────────────────
def test_slow_page_flagged(report, config):
    config.thresholds.slow_page_seconds = 1.0
    report.pages = [make_page("https://example.com/a", load_time=3.0)]
    performance.check(report, config)
    assert any("Slow response" in m for m in _messages(report))


def test_server_error_flagged(report, config):
    report.pages = [make_page("https://example.com/a", status_code=500)]
    performance.check(report, config)
    assert any(i.severity is Severity.ERROR for i in report.issues)


# ── broken links ─────────────────────────────────────────────────────────────
def test_broken_internal_link_detected(report, config):
    report.pages = [make_page("https://example.com/good", status_code=200)]
    link_sources = {"https://example.com/missing": {"https://example.com/good"}}
    fetcher = FakeFetcher({})  # /missing -> default 404
    links.check(report, config, link_sources, fetcher)
    assert any("Broken internal link" in m for m in _messages(report))


def test_existing_link_not_flagged(report, config):
    report.pages = [make_page("https://example.com/good", status_code=200)]
    link_sources = {"https://example.com/good": {"https://example.com/good"}}
    fetcher = FakeFetcher({})
    links.check(report, config, link_sources, fetcher)
    assert not any("Broken internal link" in m for m in _messages(report))

# robots.txt / sitemap.xml coverage moved to test_indexability.py (folded into
# the indexability pillar).
