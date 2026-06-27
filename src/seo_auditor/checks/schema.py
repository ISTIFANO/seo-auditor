"""Structured data (schema.org) checks."""

from __future__ import annotations

from ..config import Config
from ..models import AuditReport, Issue, Severity

CATEGORY = "Schema markup"


def check(report: AuditReport, config: Config) -> None:
    for page in report.pages:
        if not (page.ok and page.is_html):
            continue

        invalid = [t for t in page.schema_types if "invalid" in t.lower()]
        if invalid:
            report.add(Issue(
                CATEGORY, Severity.ERROR,
                "Structured data present but not valid JSON", page.url,
            ))
            continue

        if not page.schema_types:
            report.add(Issue(
                CATEGORY, Severity.INFO,
                "No structured data (JSON-LD / microdata) found", page.url,
                detail="Adding schema.org markup can enable rich results.",
            ))
