"""robots.txt and sitemap.xml checks."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

from ..config import Config
from ..http import Fetcher
from ..models import AuditReport, Issue, Severity
from ..urls import same_site

CATEGORY = "Sitemap & robots"


def check(report: AuditReport, config: Config, fetcher: Fetcher) -> None:
    base = urlparse(config.start_url)
    origin = f"{base.scheme}://{base.netloc}"

    sitemaps_from_robots = _check_robots(report, config, fetcher, origin)
    _check_sitemaps(report, config, fetcher, origin, sitemaps_from_robots)


def _check_robots(
    report: AuditReport, config: Config, fetcher: Fetcher, origin: str
) -> list[str]:
    url = f"{origin}/robots.txt"
    result = fetcher.get(url)

    if result.error or result.status_code == 404:
        report.add(Issue(
            CATEGORY, Severity.WARNING, "No robots.txt found", url,
            detail="A robots.txt lets you guide crawlers and point to your sitemap.",
        ))
        return []
    if result.status_code >= 400:
        report.add(Issue(
            CATEGORY, Severity.WARNING,
            f"robots.txt returned HTTP {result.status_code}", url,
        ))
        return []
    if "html" in result.content_type:
        report.add(Issue(
            CATEGORY, Severity.WARNING,
            "robots.txt looks like an HTML page (likely a soft-404)", url,
        ))
        return []

    text = result.text
    sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", text)
    if not sitemaps:
        report.add(Issue(
            CATEGORY, Severity.INFO,
            "robots.txt does not reference a Sitemap", url,
            detail="Add a `Sitemap: https://…/sitemap.xml` line.",
        ))

    # Catch a blanket block of the whole site under User-agent: *.
    if _blocks_everything(text):
        report.add(Issue(
            CATEGORY, Severity.WARNING,
            "robots.txt disallows the entire site for all crawlers", url,
            detail="`Disallow: /` under `User-agent: *` hides the site from search engines "
                   "(intended only for staging).",
        ))
    return sitemaps


def _blocks_everything(text: str) -> bool:
    agent_all = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        key, _, value = line.partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            agent_all = value == "*"
        elif key == "disallow" and agent_all and value == "/":
            return True
    return False


def _check_sitemaps(
    report: AuditReport,
    config: Config,
    fetcher: Fetcher,
    origin: str,
    from_robots: list[str],
) -> None:
    candidates = list(dict.fromkeys(from_robots or [f"{origin}/sitemap.xml"]))
    any_ok = False

    for url in candidates:
        result = fetcher.get(url)
        if result.error or result.status_code == 404:
            report.add(Issue(
                CATEGORY, Severity.WARNING, "Sitemap not found", url,
            ))
            continue
        if result.status_code >= 400:
            report.add(Issue(
                CATEGORY, Severity.WARNING,
                f"Sitemap returned HTTP {result.status_code}", url,
            ))
            continue

        try:
            root = ET.fromstring(result.text)
        except ET.ParseError as exc:
            report.add(Issue(
                CATEGORY, Severity.ERROR, "Sitemap is not valid XML", url,
                detail=str(exc),
            ))
            continue

        any_ok = True
        tag = root.tag.split("}")[-1]
        locs = [el.text.strip() for el in root.iter() if el.tag.split("}")[-1] == "loc" and el.text]

        if not locs:
            report.add(Issue(
                CATEGORY, Severity.WARNING, "Sitemap contains no <loc> URLs", url,
            ))
            continue

        kind = "sitemap index" if tag == "sitemapindex" else "sitemap"
        report.add(Issue(
            CATEGORY, Severity.INFO,
            f"Found {kind} with {len(locs)} entr{'y' if len(locs) == 1 else 'ies'}", url,
        ))

        off_domain = [u for u in locs if not same_site(u, config.start_url)]
        if off_domain:
            report.add(Issue(
                CATEGORY, Severity.WARNING,
                f"{len(off_domain)} sitemap URL(s) point to a different domain", url,
                detail="e.g. " + ", ".join(off_domain[:3]),
            ))

    if not any_ok and not from_robots:
        # Already emitted a "not found" per candidate; add a nudge only once.
        report.add(Issue(
            CATEGORY, Severity.INFO,
            "No XML sitemap detected", f"{origin}/sitemap.xml",
            detail="A sitemap helps search engines discover all your pages.",
        ))
