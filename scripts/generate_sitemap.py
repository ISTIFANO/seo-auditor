#!/usr/bin/env python3
"""Fetch a site's robots.txt and generate a sitemap.xml from a polite crawl.

Usage:
    python scripts/generate_sitemap.py https://your-domain.com
    python scripts/generate_sitemap.py https://your-domain.com -o out/ -m 300 -d 0.5

Writes sitemap.xml and robots.txt to the output directory. robots.txt is the
site's existing file if it has one, otherwise a generated template that points
at the sitemap. Only crawl sites you own / are authorised to test.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from seo_auditor.config import Config  # noqa: E402
from seo_auditor.crawler import Crawler  # noqa: E402
from seo_auditor.http import Fetcher  # noqa: E402
from seo_auditor.sitemap import build_robots, build_sitemap, origin_of, sitemap_urls  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate sitemap.xml and fetch robots.txt for a site you own.")
    p.add_argument("url", help="Start URL, e.g. https://example.com")
    p.add_argument("-o", "--out-dir", default=".", help="Where to write the files (default: current dir)")
    p.add_argument("-m", "--max-pages", type=int, default=200, help="Max pages to crawl")
    p.add_argument("-d", "--delay", type=float, default=1.0, help="Seconds between requests (rate limit)")
    p.add_argument("-q", "--quiet", action="store_true", help="Don't print per-page progress")
    args = p.parse_args(argv)

    config = Config()
    config.start_url = args.url
    config.crawl.max_pages = args.max_pages
    config.crawl.delay = args.delay

    fetcher = Fetcher(delay=config.crawl.delay, timeout=config.crawl.timeout,
                      user_agent=config.crawl.user_agent)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    origin = origin_of(config.start_url)

    print(f"Crawling {config.start_url} (max {args.max_pages} pages, {args.delay}s delay)…")
    try:
        crawler = Crawler(config, fetcher)
        pages = crawler.crawl(
            on_page=None if args.quiet
            else (lambda pg: print(f"  [{pg.error or pg.status_code}] {pg.url}"))
        )

        sitemap_path = out / "sitemap.xml"
        sitemap_path.write_text(build_sitemap(pages), encoding="utf-8")
        url_count = len(sitemap_urls(pages))

        robots_path = out / "robots.txt"
        existing = fetcher.get(f"{origin}/robots.txt")
        if existing.ok and "html" not in existing.content_type and existing.text.strip():
            robots_path.write_text(existing.text, encoding="utf-8")
            robots_note = "fetched the site's existing robots.txt"
        else:
            robots_path.write_text(build_robots(origin, f"{origin}/sitemap.xml"), encoding="utf-8")
            robots_note = "no robots.txt found — wrote a generated template"
    finally:
        fetcher.close()

    print()
    print(f"  sitemap.xml : {url_count} URL(s)  ->  {sitemap_path}")
    print(f"  robots.txt  : {robots_note}  ->  {robots_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
