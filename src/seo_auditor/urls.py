"""URL normalisation and same-site helpers."""

from __future__ import annotations

from urllib.parse import urldefrag, urljoin, urlparse, urlunparse

# Schemes / link targets we never want to crawl.
_SKIP_PREFIXES = ("mailto:", "tel:", "javascript:", "data:", "sms:", "ftp:")


def normalize(url: str) -> str:
    """Canonicalise a URL: drop fragments, lowercase host, strip default ports,
    and remove a trailing slash on non-root paths so '/a' and '/a/' dedupe."""
    url, _ = urldefrag(url.strip())
    parts = urlparse(url)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    if (scheme == "http" and netloc.endswith(":80")) or (
        scheme == "https" and netloc.endswith(":443")
    ):
        netloc = netloc.rsplit(":", 1)[0]
    path = parts.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((scheme, netloc, path, parts.params, parts.query, ""))


def registrable_host(url: str) -> str:
    """Host without a leading 'www.' so example.com == www.example.com."""
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def same_site(url: str, base: str) -> bool:
    return registrable_host(url) == registrable_host(base)


def is_crawlable(url: str) -> bool:
    lowered = url.strip().lower()
    if not lowered or lowered.startswith("#"):
        return False
    if lowered.startswith(_SKIP_PREFIXES):
        return False
    scheme = urlparse(url).scheme.lower()
    return scheme in ("", "http", "https")


def resolve(base_url: str, href: str) -> str | None:
    """Turn a possibly-relative href into an absolute, normalised URL."""
    if not is_crawlable(href):
        return None
    try:
        return normalize(urljoin(base_url, href))
    except ValueError:
        return None
