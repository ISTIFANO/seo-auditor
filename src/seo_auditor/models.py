"""Data models shared across the crawler, checks and report."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    """How serious an issue is. Ordered worst-first for sorting/grouping.

    `critical`/`warning`/`notice` are the canonical levels used by the pillar
    modules; `error`/`info` are retained aliases for the older checks.
    """

    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    NOTICE = "notice"
    INFO = "info"

    @property
    def rank(self) -> int:
        return {"critical": 0, "error": 0, "warning": 1, "notice": 2, "info": 2}[self.value]


class Pillar(str, Enum):
    """Audit pillar an issue belongs to."""

    INDEXABILITY = "Crawl & indexability"
    PERFORMANCE = "Technical & performance"
    STRUCTURED_DATA = "Structured data"
    LINKS = "Links"
    CONTENT = "Content & keywords"


@dataclass
class Issue:
    """A single finding produced by a check or pillar.

    `pillar` and `recommended_fix` are optional so the older checks keep working
    while pillars populate them; every pillar issue ships a concrete fix.
    """

    category: str
    severity: Severity
    message: str
    url: str = ""
    detail: str = ""
    pillar: str = ""
    recommended_fix: str = ""


@dataclass
class ImageRef:
    src: str
    alt: str | None  # None == attribute missing entirely; "" == present but empty


@dataclass
class Page:
    """A single crawled URL and the SEO-relevant data extracted from it."""

    url: str
    status_code: int = 0
    load_time: float = 0.0          # seconds for the server response + download
    content_type: str = ""
    size_bytes: int = 0
    title: str | None = None
    meta_description: str | None = None
    meta_robots: str | None = None
    canonical: str | None = None
    depth: int = 0                  # clicks from the start URL (BFS level)
    final_url: str = ""             # URL after following redirects
    redirect_chain: list[str] = field(default_factory=list)  # intermediate hops
    hreflang: list[tuple[str, str]] = field(default_factory=list)  # (lang, href)
    h1_count: int = 0
    # Content captured for inferred keyword analysis (on-page signals only).
    h1_texts: list[str] = field(default_factory=list)
    h2_texts: list[str] = field(default_factory=list)
    h3_texts: list[str] = field(default_factory=list)
    first_paragraph: str = ""
    body_text: str = ""
    anchor_texts: list[str] = field(default_factory=list)
    meta_keywords: str | None = None
    internal_links: list[str] = field(default_factory=list)
    external_links: list[str] = field(default_factory=list)
    images: list[ImageRef] = field(default_factory=list)
    schema_types: list[str] = field(default_factory=list)
    error: str | None = None        # set when the fetch failed outright

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status_code < 300

    @property
    def is_html(self) -> bool:
        return "html" in (self.content_type or "")

    @property
    def has_schema(self) -> bool:
        return bool(self.schema_types)


@dataclass
class AuditReport:
    """Everything produced by one audit run."""

    domain: str
    start_url: str
    pages: list[Page] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    keywords: dict | None = None    # inferred keyword analysis (see keywords.py)
    started_at: str = ""
    finished_at: str = ""

    def add(self, issue: Issue) -> None:
        self.issues.append(issue)

    def count(self, severity: Severity) -> int:
        return sum(1 for i in self.issues if i.severity is severity)
