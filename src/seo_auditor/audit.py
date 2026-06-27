"""Run a full audit: crawl the site, then apply every check."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from .checks import images, links, performance, schema, titles
from .config import Config
from .crawler import Crawler
from .http import Fetcher
from .keywords import analyze_keywords
from .models import AuditReport, Page
from .pillars import indexability
from .urls import registrable_host


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run_audit(config: Config, on_page: Callable[[Page], None] | None = None) -> AuditReport:
    if not config.start_url:
        raise ValueError("No start_url configured. Pass a URL or set it in the config file.")

    fetcher = Fetcher(
        delay=config.crawl.delay,
        timeout=config.crawl.timeout,
        user_agent=config.crawl.user_agent,
    )
    report = AuditReport(
        domain=registrable_host(config.start_url),
        start_url=config.start_url,
        started_at=_now(),
    )
    try:
        crawler = Crawler(config, fetcher)
        report.pages = crawler.crawl(on_page=on_page)

        # Page-level checks (operate purely on crawl data).
        titles.check(report, config)
        images.check(report, config)
        performance.check(report, config)
        schema.check(report, config)

        # Pillar 1 — crawl & indexability (folds in the old robots/sitemap check).
        indexability.analyze(report, config, crawler.link_sources, fetcher)

        # Network-touching checks (reuse the rate-limited fetcher).
        links.check(report, config, crawler.link_sources, fetcher)

        # Inferred keyword analysis (offline, from crawl data only).
        try:
            report.keywords = analyze_keywords(report.pages)
        except Exception:  # noqa: BLE001 - never let analysis break the audit
            report.keywords = None
    finally:
        fetcher.close()

    report.finished_at = _now()
    # Sort issues worst-first, then by category for a tidy report.
    report.issues.sort(key=lambda i: (i.severity.rank, i.category, i.url))
    return report
