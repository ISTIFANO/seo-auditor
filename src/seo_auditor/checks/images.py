"""Image alt-text checks."""

from __future__ import annotations

from ..config import Config
from ..models import AuditReport, Issue, Severity

CATEGORY = "Images / alt text"


def check(report: AuditReport, config: Config) -> None:
    for page in report.pages:
        if not (page.ok and page.is_html) or not page.images:
            continue

        missing = [img for img in page.images if img.alt is None]
        empty = [img for img in page.images if img.alt == ""]

        if missing:
            report.add(Issue(
                CATEGORY, Severity.WARNING,
                f"{len(missing)} image(s) missing an alt attribute", page.url,
                detail=_sample(img.src for img in missing),
            ))
        if empty:
            # Empty alt is valid for purely decorative images, so this is info.
            report.add(Issue(
                CATEGORY, Severity.INFO,
                f"{len(empty)} image(s) have an empty alt attribute "
                "(fine if decorative, otherwise add a description)", page.url,
                detail=_sample(img.src for img in empty),
            ))


def _sample(srcs, limit: int = 5) -> str:
    items = [s or "(no src)" for s in srcs]
    shown = items[:limit]
    suffix = f" … (+{len(items) - limit} more)" if len(items) > limit else ""
    return "e.g. " + ", ".join(shown) + suffix
