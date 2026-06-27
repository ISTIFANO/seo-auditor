"""Title tag and meta description checks (missing, duplicate, length)."""

from __future__ import annotations

from collections import defaultdict

from ..config import Config
from ..models import AuditReport, Issue, Severity

CATEGORY = "Titles & meta"


def check(report: AuditReport, config: Config) -> None:
    th = config.thresholds
    pages = [p for p in report.pages if p.ok and p.is_html]

    titles: dict[str, list[str]] = defaultdict(list)
    descriptions: dict[str, list[str]] = defaultdict(list)

    for page in pages:
        # ── Title tag ─────────────────────────────────────────────────────────
        if not page.title:
            report.add(Issue(CATEGORY, Severity.ERROR, "Missing <title> tag", page.url))
        else:
            titles[page.title].append(page.url)
            length = len(page.title)
            if length < th.title_min:
                report.add(Issue(
                    CATEGORY, Severity.WARNING,
                    f"Title is very short ({length} chars)", page.url,
                    detail=f"“{page.title}” — aim for {th.title_min}–{th.title_max} characters.",
                ))
            elif length > th.title_max:
                report.add(Issue(
                    CATEGORY, Severity.WARNING,
                    f"Title is long ({length} chars) and may be truncated in results",
                    page.url,
                    detail=f"“{page.title}” — aim for {th.title_min}–{th.title_max} characters.",
                ))

        # ── Meta description ──────────────────────────────────────────────────
        if page.meta_description is None:
            report.add(Issue(
                CATEGORY, Severity.WARNING, "Missing meta description", page.url,
            ))
        elif page.meta_description == "":
            report.add(Issue(
                CATEGORY, Severity.WARNING, "Empty meta description", page.url,
            ))
        else:
            descriptions[page.meta_description].append(page.url)
            length = len(page.meta_description)
            if length < th.meta_description_min:
                report.add(Issue(
                    CATEGORY, Severity.INFO,
                    f"Meta description is short ({length} chars)", page.url,
                    detail=f"Aim for {th.meta_description_min}–{th.meta_description_max} characters.",
                ))
            elif length > th.meta_description_max:
                report.add(Issue(
                    CATEGORY, Severity.INFO,
                    f"Meta description is long ({length} chars) and may be truncated",
                    page.url,
                    detail=f"Aim for {th.meta_description_min}–{th.meta_description_max} characters.",
                ))

    _report_duplicates(report, titles, "title")
    _report_duplicates(report, descriptions, "meta description")


def _report_duplicates(report: AuditReport, seen: dict[str, list[str]], label: str) -> None:
    for value, urls in seen.items():
        if len(urls) > 1:
            preview = (value[:70] + "…") if len(value) > 70 else value
            report.add(Issue(
                CATEGORY, Severity.WARNING,
                f"Duplicate {label} shared by {len(urls)} pages",
                urls[0],
                detail=f"“{preview}” also on: " + ", ".join(urls[1:]),
            ))
