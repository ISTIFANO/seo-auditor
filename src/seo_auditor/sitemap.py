"""Build a sitemap.xml from crawled pages, and a robots.txt template."""

from __future__ import annotations

from datetime import date
from urllib.parse import urlparse
from xml.sax.saxutils import escape

from .models import Page


def sitemap_urls(pages: list[Page]) -> list[str]:
    """The crawlable, successful HTML URLs that belong in a sitemap."""
    return sorted({p.url for p in pages if p.ok and p.is_html})


def build_sitemap(pages: list[Page], *, lastmod: str | None = None) -> str:
    """Render a valid <urlset> sitemap.xml from the crawled pages."""
    lastmod = lastmod or date.today().isoformat()
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url in sitemap_urls(pages):
        lines.append(
            f"  <url><loc>{escape(url)}</loc><lastmod>{lastmod}</lastmod></url>"
        )
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def origin_of(url: str) -> str:
    parts = urlparse(url)
    return f"{parts.scheme}://{parts.netloc}"


def build_robots(origin: str, sitemap_url: str | None = None) -> str:
    """A sensible, permissive robots.txt template that points to the sitemap."""
    sitemap_url = sitemap_url or f"{origin.rstrip('/')}/sitemap.xml"
    return "User-agent: *\nAllow: /\n\nSitemap: " + sitemap_url + "\n"
