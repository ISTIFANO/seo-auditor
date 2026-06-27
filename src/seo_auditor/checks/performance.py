"""Page load / response checks.

Note: this measures *server response + download time* over HTTP (TTFB-ish),
not full browser render time. It's a cheap proxy that surfaces slow endpoints
and heavy HTML payloads — useful for spotting outliers on your own server.
"""

from __future__ import annotations

from ..config import Config
from ..models import AuditReport, Issue, Severity

CATEGORY = "Page load"


def check(report: AuditReport, config: Config) -> None:
    th = config.thresholds
    for page in report.pages:
        if page.error:
            report.add(Issue(
                CATEGORY, Severity.ERROR, "Request failed", page.url,
                detail=page.error,
            ))
            continue

        if page.status_code >= 500:
            report.add(Issue(
                CATEGORY, Severity.ERROR,
                f"Server error (HTTP {page.status_code})", page.url,
            ))
        elif page.status_code in (401, 403):
            report.add(Issue(
                CATEGORY, Severity.WARNING,
                f"Access blocked (HTTP {page.status_code})", page.url,
            ))

        if page.is_html and page.load_time > th.slow_page_seconds:
            report.add(Issue(
                CATEGORY, Severity.WARNING,
                f"Slow response: {page.load_time:.2f}s "
                f"(over {th.slow_page_seconds:.1f}s)", page.url,
            ))

        size_kb = page.size_bytes / 1024
        if page.is_html and size_kb > th.heavy_page_kb:
            report.add(Issue(
                CATEGORY, Severity.INFO,
                f"Heavy HTML payload: {size_kb:.0f} KB "
                f"(over {th.heavy_page_kb} KB)", page.url,
            ))
