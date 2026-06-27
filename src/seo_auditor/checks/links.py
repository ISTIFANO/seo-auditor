"""Broken internal link checks.

Uses the crawl results for pages already fetched, and issues additional
(rate-limited) HEAD/GET requests for internal link targets that the crawl never
reached (e.g. beyond max_pages or non-HTML files).
"""

from __future__ import annotations

from ..config import Config
from ..http import Fetcher
from ..models import AuditReport, Issue, Severity

CATEGORY = "Broken links"


def check(
    report: AuditReport,
    config: Config,
    link_sources: dict[str, set[str]],
    fetcher: Fetcher,
) -> None:
    # Status of everything we already fetched during the crawl.
    crawled: dict[str, tuple[int, str | None]] = {
        page.url: (page.status_code, page.error) for page in report.pages
    }

    for target in sorted(link_sources):
        sources = sorted(link_sources[target])

        if target in crawled:
            status, error = crawled[target]
        else:
            result = fetcher.get(target, head_first=True)
            status, error = result.status_code, result.error

        if error:
            _flag(report, target, sources, f"request failed ({error})")
        elif status >= 400:
            _flag(report, target, sources, f"HTTP {status}")


def _flag(report: AuditReport, target: str, sources: list[str], reason: str) -> None:
    shown = sources[:5]
    suffix = f" (+{len(sources) - 5} more)" if len(sources) > 5 else ""
    report.add(Issue(
        CATEGORY, Severity.ERROR,
        f"Broken internal link — {reason}", target,
        detail="Linked from: " + ", ".join(shown) + suffix,
    ))
