"""Tests for the sitemap.xml / robots.txt builder."""

import xml.etree.ElementTree as ET

from seo_auditor.sitemap import build_robots, build_sitemap, origin_of, sitemap_urls

from .conftest import make_page


def test_sitemap_includes_only_ok_html_pages():
    pages = [
        make_page("https://example.com/", status_code=200, content_type="text/html"),
        make_page("https://example.com/about", status_code=200, content_type="text/html"),
        make_page("https://example.com/missing", status_code=404, content_type="text/html"),
        make_page("https://example.com/file.pdf", status_code=200, content_type="application/pdf"),
    ]
    urls = sitemap_urls(pages)
    assert urls == ["https://example.com/", "https://example.com/about"]


def test_sitemap_is_valid_xml_with_locs():
    pages = [make_page("https://example.com/a", status_code=200, content_type="text/html")]
    xml = build_sitemap(pages, lastmod="2026-01-01")
    root = ET.fromstring(xml)
    assert root.tag.endswith("urlset")
    locs = [el.text for el in root.iter() if el.tag.endswith("loc")]
    assert locs == ["https://example.com/a"]
    assert "2026-01-01" in xml


def test_sitemap_escapes_query_ampersands():
    pages = [make_page("https://example.com/p?a=1&b=2", status_code=200, content_type="text/html")]
    xml = build_sitemap(pages)
    assert "&amp;" in xml
    ET.fromstring(xml)  # must still parse


def test_robots_template_points_to_sitemap():
    robots = build_robots("https://example.com", "https://example.com/sitemap.xml")
    assert "User-agent: *" in robots
    assert "Sitemap: https://example.com/sitemap.xml" in robots


def test_origin_of():
    assert origin_of("https://example.com/a/b?x=1") == "https://example.com"
