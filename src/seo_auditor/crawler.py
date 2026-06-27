"""Breadth-first, rate-limited crawler for a single site you own."""

from __future__ import annotations

import urllib.robotparser
from collections import deque
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .config import Config
from .http import Fetcher
from .models import ImageRef, Page
from .urls import normalize, registrable_host, resolve, same_site


def _make_soup(html: str) -> BeautifulSoup:
    """Parse with lxml when available, otherwise the stdlib parser."""
    try:
        return BeautifulSoup(html, "lxml")
    except Exception:
        return BeautifulSoup(html, "html.parser")


class Crawler:
    def __init__(self, config: Config, fetcher: Fetcher | None = None) -> None:
        self.config = config
        self.fetcher = fetcher or Fetcher(
            delay=config.crawl.delay,
            timeout=config.crawl.timeout,
            user_agent=config.crawl.user_agent,
        )
        # link target -> set of pages that link to it (for broken-link reporting)
        self.link_sources: dict[str, set[str]] = {}
        # Hosts allowed to crawl: the start host plus any user-provided allowlist.
        self._allow_hosts = {
            a.strip().lower().removeprefix("www.")
            for a in config.crawl.allowlist if a.strip()
        }
        self._robots = self._load_robots(config.start_url) if config.crawl.obey_robots else None

    def _in_scope(self, url: str) -> bool:
        """A URL is crawlable if it's the start host or on the allowlist."""
        return same_site(url, self.config.start_url) or registrable_host(url) in self._allow_hosts

    # ── robots.txt ───────────────────────────────────────────────────────────
    def _load_robots(self, start_url: str):
        parts = urlparse(start_url)
        robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
        rp = urllib.robotparser.RobotFileParser()
        try:
            result = self.fetcher.get(robots_url)
            if result.ok and result.text:
                rp.parse(result.text.splitlines())
            else:
                rp.parse([])  # nothing to obey
        except Exception:
            rp.parse([])
        return rp

    def _allowed(self, url: str) -> bool:
        if self._robots is None:
            return True
        try:
            return self._robots.can_fetch(self.config.crawl.user_agent, url)
        except Exception:
            return True

    # ── crawl ────────────────────────────────────────────────────────────────
    def crawl(self, on_page=None) -> list[Page]:
        start = normalize(self.config.start_url)
        queue: deque[tuple[str, int]] = deque([(start, 0)])
        seen: set[str] = {start}
        pages: list[Page] = []

        while queue and len(pages) < self.config.crawl.max_pages:
            url, depth = queue.popleft()
            if not (self._in_scope(url) and self._allowed(url)):
                continue
            page = self._fetch_page(url)
            page.depth = depth
            pages.append(page)
            if on_page:
                on_page(page)

            # Only follow links from successfully parsed HTML pages.
            if page.ok and page.is_html:
                # `<meta robots nofollow>` means: don't follow this page's links.
                follow = not (
                    self.config.crawl.respect_meta_robots
                    and page.meta_robots
                    and "nofollow" in page.meta_robots
                )
                for link in page.internal_links:
                    self.link_sources.setdefault(link, set()).add(url)
                    if follow and link not in seen and len(seen) < self.config.crawl.max_pages * 5:
                        seen.add(link)
                        queue.append((link, depth + 1))
        return pages

    def _fetch_page(self, url: str) -> Page:
        result = self.fetcher.get(url)
        page = Page(
            url=url,
            status_code=result.status_code,
            load_time=result.elapsed,
            content_type=result.content_type,
            size_bytes=result.content_length,
            final_url=result.url,
            redirect_chain=result.redirects,
            error=result.error,
        )
        if not result.ok or "html" not in result.content_type:
            return page
        self._extract(page, result.text)
        return page

    # ── HTML extraction ──────────────────────────────────────────────────────
    def _extract(self, page: Page, html: str) -> None:
        soup = _make_soup(html)

        if soup.title and soup.title.string:
            page.title = soup.title.string.strip()

        desc = soup.find("meta", attrs={"name": "description"})
        if desc and desc.get("content") is not None:
            page.meta_description = desc["content"].strip()

        robots = soup.find("meta", attrs={"name": "robots"})
        if robots and robots.get("content"):
            page.meta_robots = robots["content"].strip().lower()

        canonical = soup.find("link", attrs={"rel": "canonical"})
        if canonical and canonical.get("href"):
            page.canonical = canonical["href"].strip()

        for ln in soup.find_all("link", attrs={"rel": "alternate"}):
            lang, href = ln.get("hreflang"), ln.get("href")
            if lang and href:
                page.hreflang.append((lang.strip().lower(), href.strip()))

        # Headings (text kept for inferred keyword analysis)
        page.h1_texts = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
        page.h2_texts = [h.get_text(" ", strip=True) for h in soup.find_all("h2")]
        page.h3_texts = [h.get_text(" ", strip=True) for h in soup.find_all("h3")]
        page.h1_count = len(page.h1_texts)

        meta_kw = soup.find("meta", attrs={"name": "keywords"})
        if meta_kw and meta_kw.get("content"):
            page.meta_keywords = meta_kw["content"].strip()

        first_p = soup.find("p")
        if first_p:
            page.first_paragraph = first_p.get_text(" ", strip=True)

        for img in soup.find_all("img"):
            alt = img.get("alt")  # missing attr -> None
            page.images.append(ImageRef(src=(img.get("src") or "").strip(), alt=alt))

        page.schema_types = self._schema_types(soup)
        self._collect_links(page, soup)

        # Visible body text — strip non-content tags first.
        scope = soup.body or soup
        for tag in scope(["script", "style", "noscript", "template", "svg"]):
            tag.decompose()
        page.body_text = scope.get_text(" ", strip=True)

    def _collect_links(self, page: Page, soup: BeautifulSoup) -> None:
        internal: set[str] = set()
        external: set[str] = set()
        anchors: list[str] = []
        for a in soup.find_all("a", href=True):
            text = a.get_text(" ", strip=True)
            if text:
                anchors.append(text)
            target = resolve(page.url, a["href"])
            if not target:
                continue
            if self._in_scope(target):
                internal.add(target)
            else:
                external.add(target)
        page.internal_links = sorted(internal)
        page.external_links = sorted(external)
        page.anchor_texts = anchors

    @staticmethod
    def _schema_types(soup: BeautifulSoup) -> list[str]:
        """Detect structured data: JSON-LD, Microdata and RDFa."""
        import json

        types: set[str] = set()

        for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
            raw = tag.string or tag.get_text() or ""
            try:
                data = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                types.add("JSON-LD (invalid)")
                continue
            for node in data if isinstance(data, list) else [data]:
                if isinstance(node, dict) and node.get("@type"):
                    t = node["@type"]
                    types.update(t if isinstance(t, list) else [str(t)])

        for tag in soup.find_all(attrs={"itemscope": True}):
            itemtype = tag.get("itemtype")
            if itemtype:
                types.add(str(itemtype).rstrip("/").split("/")[-1] + " (microdata)")
            else:
                types.add("microdata")

        for tag in soup.find_all(attrs={"typeof": True}):
            types.add(str(tag.get("typeof")) + " (RDFa)")

        return sorted(types)
