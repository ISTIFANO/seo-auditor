"""Pillar 1 — crawl & indexability.

Per page: HTTP status, redirect chains/loops, <meta robots>, canonical health,
crawl depth, orphan pages. Site level: robots.txt, sitemap.xml (validity +
sync with the crawl), and hreflang reciprocity. Folds in the old
`checks/site_files.py` robots/sitemap logic.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

from ..config import Config
from ..models import AuditReport, Issue, Pillar, Severity
from ..urls import normalize, registrable_host, same_site

PILLAR = Pillar.INDEXABILITY.value
_LANG_RE = re.compile(r"^[a-z]{2,3}(-[a-z]{2,4})?$")


def _add(report: AuditReport, severity: Severity, message: str, url: str, fix: str, detail: str = "") -> None:
    report.add(Issue(category=PILLAR, severity=severity, message=message, url=url,
                     detail=detail, pillar=PILLAR, recommended_fix=fix))


def analyze(report: AuditReport, config: Config, link_sources: dict[str, set[str]], fetcher) -> None:
    _per_page(report, config)
    _orphans(report, config, link_sources)

    origin = "{0.scheme}://{0.netloc}".format(urlparse(config.start_url))
    sitemaps = _robots(report, config, fetcher, origin)
    _sitemaps(report, config, fetcher, origin, sitemaps)
    _hreflang(report, config)


# ── Per-page ─────────────────────────────────────────────────────────────────
def _per_page(report: AuditReport, config: Config) -> None:
    ix = config.indexability
    host = registrable_host(config.start_url)

    for p in report.pages:
        # HTTP status (runs for every page, HTML or not).
        if p.error:
            _add(report, Severity.CRITICAL, "Request failed", p.url,
                 "Make sure the URL is reachable from a normal client.", detail=p.error)
            continue
        if p.status_code >= 500:
            _add(report, Severity.CRITICAL, f"Server error (HTTP {p.status_code})", p.url,
                 "Fix the server error so users and crawlers can load the page.")
        elif p.status_code >= 400:
            _add(report, Severity.CRITICAL, f"Client error (HTTP {p.status_code})", p.url,
                 "Restore the page, or 301-redirect it to a relevant replacement.")

        # Redirect chains / loops.
        chain = [*p.redirect_chain, p.final_url or p.url]
        if len(chain) > 1:
            if len(set(chain)) < len(chain):
                _add(report, Severity.CRITICAL, "Redirect loop detected", p.url,
                     "Break the loop so the URL resolves to a single final page.",
                     detail=" -> ".join(chain))
            elif len(p.redirect_chain) > ix.max_redirect_chain:
                _add(report, Severity.WARNING,
                     f"Long redirect chain ({len(p.redirect_chain)} hops)", p.url,
                     "Point the first URL straight at the final destination.",
                     detail=" -> ".join(chain))

        if not (p.ok and p.is_html):
            continue

        robots = (p.meta_robots or "").lower()
        if "noindex" in robots:
            _add(report, Severity.WARNING, "Page is set to noindex", p.url,
                 "Remove noindex if this page should appear in search results.")
        if "nofollow" in robots:
            _add(report, Severity.NOTICE, "Page links are set to nofollow", p.url,
                 "Remove nofollow if internal links here should pass crawl/equity.")

        _canonical(report, p, host)

        if p.depth > ix.max_crawl_depth:
            _add(report, Severity.NOTICE, f"Deep page (depth {p.depth})", p.url,
                 "Add internal links from higher-level pages to reduce its depth.")


def _canonical(report: AuditReport, p, host: str) -> None:
    if not p.canonical:
        _add(report, Severity.NOTICE, "Missing canonical tag", p.url,
             "Add a self-referencing <link rel=\"canonical\">.")
        return
    if registrable_host(p.canonical) and registrable_host(p.canonical) != host:
        _add(report, Severity.WARNING, "Canonical points to another domain", p.url,
             "Point the canonical to a URL on this domain.", detail=p.canonical)
    elif normalize(p.canonical) != normalize(p.url):
        _add(report, Severity.NOTICE, "Canonical points to a different URL", p.url,
             "Confirm this page should be canonicalised there; otherwise self-canonicalise.",
             detail=p.canonical)


def _orphans(report: AuditReport, config: Config, link_sources: dict[str, set[str]]) -> None:
    start = normalize(config.start_url)
    for p in report.pages:
        if not (p.ok and p.is_html) or normalize(p.url) == start:
            continue
        if not link_sources.get(p.url):
            _add(report, Severity.WARNING, "Orphan page (no internal links point to it)", p.url,
                 "Add internal links so users and crawlers can discover this page.")


# ── robots.txt ───────────────────────────────────────────────────────────────
def _robots(report: AuditReport, config: Config, fetcher, origin: str) -> list[str]:
    url = f"{origin}/robots.txt"
    res = fetcher.get(url)
    if res.error or res.status_code == 404:
        _add(report, Severity.WARNING, "No robots.txt found", url,
             "Add a robots.txt that allows crawling and references your sitemap.")
        return []
    if res.status_code >= 400 or "html" in res.content_type:
        _add(report, Severity.WARNING, f"robots.txt is unavailable (HTTP {res.status_code})", url,
             "Serve robots.txt as plain text with a 200 response.")
        return []

    text = res.text
    sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", text)
    if not sitemaps:
        _add(report, Severity.NOTICE, "robots.txt does not reference a sitemap", url,
             "Add a `Sitemap: https://…/sitemap.xml` line.")
    if _blocks_all(text):
        _add(report, Severity.CRITICAL, "robots.txt blocks the entire site", url,
             "Remove `Disallow: /` under `User-agent: *` (keep it only on staging).")
    return sitemaps


def _blocks_all(text: str) -> bool:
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


# ── sitemap.xml ──────────────────────────────────────────────────────────────
def _sitemaps(report: AuditReport, config: Config, fetcher, origin: str, from_robots: list[str]) -> None:
    candidates = list(dict.fromkeys(from_robots or [f"{origin}/sitemap.xml"]))
    crawled = {normalize(p.url): p for p in report.pages}
    listed: set[str] = set()

    found_any = False
    for url in candidates:
        res = fetcher.get(url)
        if res.error or res.status_code == 404:
            _add(report, Severity.WARNING, "Sitemap not found", url,
                 "Publish an XML sitemap and reference it in robots.txt.")
            continue
        if res.status_code >= 400:
            _add(report, Severity.WARNING, f"Sitemap unavailable (HTTP {res.status_code})", url,
                 "Serve the sitemap with a 200 response.")
            continue
        try:
            root = ET.fromstring(res.text)
        except ET.ParseError as exc:
            _add(report, Severity.CRITICAL, "Sitemap is not valid XML", url,
                 "Fix the XML so search engines can parse it.", detail=str(exc))
            continue

        found_any = True
        locs = [el.text.strip() for el in root.iter()
                if el.tag.split("}")[-1] == "loc" and el.text]
        if not locs:
            _add(report, Severity.WARNING, "Sitemap contains no <loc> URLs", url,
                 "List your indexable URLs inside <url><loc>…</loc></url> entries.")
            continue

        off = [u for u in locs if not same_site(u, config.start_url)]
        if off:
            _add(report, Severity.WARNING,
                 f"{len(off)} sitemap URL(s) point to another domain", url,
                 "Only list URLs on this domain in the sitemap.", detail=", ".join(off[:3]))

        # Reachability: any listed URL that we crawled and found broken.
        for u in locs:
            listed.add(normalize(u))
            page = crawled.get(normalize(u))
            if page and not page.ok:
                _add(report, Severity.WARNING, "Sitemap lists a broken URL", u,
                     "Remove or fix URLs in the sitemap that return errors.",
                     detail=page.error or f"HTTP {page.status_code}")

    if found_any and config.indexability.check_sitemap_sync:
        missing = [normalize(p.url) for p in report.pages
                   if p.ok and p.is_html and normalize(p.url) not in listed]
        if missing:
            _add(report, Severity.NOTICE,
                 f"{len(missing)} crawled page(s) are missing from the sitemap",
                 f"{origin}/sitemap.xml",
                 "Add these indexable pages to your sitemap.",
                 detail=", ".join(missing[:5]))


# ── hreflang ─────────────────────────────────────────────────────────────────
def _hreflang(report: AuditReport, config: Config) -> None:
    by_url = {normalize(p.url): p for p in report.pages if p.ok and p.is_html}

    for p in report.pages:
        if not (p.ok and p.is_html) or not p.hreflang:
            continue
        langs = [lang for lang, _ in p.hreflang]

        for lang in langs:
            if lang != "x-default" and not _LANG_RE.match(lang):
                _add(report, Severity.NOTICE, f"Invalid hreflang code '{lang}'", p.url,
                     "Use valid ISO codes, e.g. `en`, `en-us`, or `x-default`.")

        if "x-default" not in langs:
            _add(report, Severity.NOTICE, "hreflang set has no x-default", p.url,
                 "Add an `x-default` hreflang for unmatched languages.")

        # Return-tag reciprocity (only for in-scope, crawled targets).
        for lang, href in p.hreflang:
            target = by_url.get(normalize(href))
            if target is None:
                continue
            if normalize(p.url) not in {normalize(h) for _, h in target.hreflang}:
                _add(report, Severity.WARNING, "hreflang missing a return tag", p.url,
                     "Make hreflang annotations reciprocal between the paired pages.",
                     detail=f"{p.url} -> {href} but no link back")
