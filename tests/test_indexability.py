"""Tests for the crawl & indexability pillar."""

from seo_auditor.models import Severity
from seo_auditor.pillars import indexability

from .conftest import FakeFetcher, make_page, text_result


def msgs(report):
    return [i.message for i in report.issues]


# ── Per-page ─────────────────────────────────────────────────────────────────
def test_4xx_is_critical(report, config):
    report.pages = [make_page("https://example.com/gone", status_code=404)]
    indexability._per_page(report, config)
    assert any(i.severity is Severity.CRITICAL and "Client error" in i.message for i in report.issues)
    assert all(i.recommended_fix for i in report.issues)  # every issue ships a fix


def test_redirect_loop_and_long_chain(report, config):
    config.indexability.max_redirect_chain = 2
    report.pages = [
        make_page("https://example.com/loop", final_url="https://example.com/loop",
                  redirect_chain=["https://example.com/loop", "https://example.com/x"]),
        make_page("https://example.com/chain", final_url="https://example.com/d",
                  redirect_chain=["https://example.com/a", "https://example.com/b", "https://example.com/c"]),
    ]
    indexability._per_page(report, config)
    assert any("Redirect loop" in m for m in msgs(report))
    assert any("Long redirect chain" in m for m in msgs(report))


def test_noindex_and_canonical(report, config):
    report.pages = [
        make_page("https://example.com/n", meta_robots="noindex, follow",
                  canonical="https://example.com/n"),
        make_page("https://example.com/c", canonical="https://other.com/x"),
        make_page("https://example.com/d", canonical="https://example.com/elsewhere"),
        make_page("https://example.com/e", canonical=None),
    ]
    indexability._per_page(report, config)
    m = msgs(report)
    assert any("noindex" in x for x in m)
    assert any("another domain" in x for x in m)
    assert any("different URL" in x for x in m)
    assert any("Missing canonical" in x for x in m)


def test_deep_page_notice(report, config):
    config.indexability.max_crawl_depth = 4
    report.pages = [make_page("https://example.com/deep", depth=6)]
    indexability._per_page(report, config)
    assert any("Deep page" in m for m in msgs(report))


def test_orphan_page(report, config):
    report.pages = [
        make_page("https://example.com"),            # the start (excluded)
        make_page("https://example.com/orphan"),
    ]
    indexability._orphans(report, config, link_sources={})
    assert any("Orphan page" in m for m in msgs(report))


# ── robots.txt ───────────────────────────────────────────────────────────────
def test_missing_robots(report, config):
    sitemaps = indexability._robots(report, config, FakeFetcher({}), "https://example.com")
    assert sitemaps == []
    assert any("No robots.txt" in m for m in msgs(report))


def test_robots_blocks_all(report, config):
    fetcher = FakeFetcher({
        "https://example.com/robots.txt": text_result(
            "https://example.com/robots.txt", "User-agent: *\nDisallow: /"),
    })
    indexability._robots(report, config, fetcher, "https://example.com")
    assert any(i.severity is Severity.CRITICAL and "blocks the entire site" in i.message
               for i in report.issues)


# ── sitemap.xml ──────────────────────────────────────────────────────────────
def test_sitemap_broken_url_and_sync(report, config):
    report.pages = [
        make_page("https://example.com/ok", status_code=200, content_type="text/html"),
        make_page("https://example.com/bad", status_code=404, content_type="text/html"),
    ]
    sitemap = ("<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
               "<url><loc>https://example.com/bad</loc></url></urlset>")
    fetcher = FakeFetcher({
        "https://example.com/sitemap.xml": text_result(
            "https://example.com/sitemap.xml", sitemap, content_type="application/xml"),
    })
    indexability._sitemaps(report, config, fetcher, "https://example.com", [])
    m = msgs(report)
    assert any("lists a broken URL" in x for x in m)        # /bad is 404
    assert any("missing from the sitemap" in x for x in m)  # /ok not listed


# ── hreflang ─────────────────────────────────────────────────────────────────
def test_hreflang_return_tag_and_xdefault(report, config):
    report.pages = [
        make_page("https://example.com/en", hreflang=[("fr", "https://example.com/fr")]),
        make_page("https://example.com/fr", hreflang=[("de", "https://example.com/de")]),
    ]
    indexability._hreflang(report, config)
    m = msgs(report)
    assert any("missing a return tag" in x for x in m)
    assert any("no x-default" in x for x in m)


def test_hreflang_invalid_code(report, config):
    report.pages = [make_page("https://example.com/x", hreflang=[("english", "https://example.com/x")])]
    indexability._hreflang(report, config)
    assert any("Invalid hreflang code" in m for m in msgs(report))
