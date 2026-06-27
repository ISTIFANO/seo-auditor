"""Configuration loading and merging (defaults -> YAML file -> CLI overrides)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - yaml is a hard dependency
    yaml = None  # type: ignore[assignment]


@dataclass
class CrawlConfig:
    max_pages: int = 100
    delay: float = 1.0
    timeout: float = 15.0
    user_agent: str = "SEO-Auditor/1.0 (+self-audit)"
    obey_robots: bool = True
    respect_meta_robots: bool = True
    allowlist: list[str] = field(default_factory=list)


@dataclass
class Thresholds:
    title_min: int = 10
    title_max: int = 60
    meta_description_min: int = 50
    meta_description_max: int = 160
    slow_page_seconds: float = 2.0
    heavy_page_kb: int = 500


@dataclass
class IndexabilityConfig:
    max_redirect_chain: int = 2
    max_crawl_depth: int = 4
    check_sitemap_sync: bool = True


@dataclass
class Config:
    start_url: str = ""
    output: str = "reports/seo-report.html"          # HTML report path
    json_output: str = "reports/seo-report.json"     # machine-readable report path
    crawl: CrawlConfig = field(default_factory=CrawlConfig)
    thresholds: Thresholds = field(default_factory=Thresholds)
    indexability: IndexabilityConfig = field(default_factory=IndexabilityConfig)

    # ── loading ──────────────────────────────────────────────────────────────
    @classmethod
    def load(cls, path: str | Path | None = None) -> "Config":
        """Build a Config from defaults, optionally overlaid with a YAML file."""
        cfg = cls()
        if path is None:
            return cfg
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")
        if yaml is None:
            raise RuntimeError("PyYAML is required to read a config file. `pip install PyYAML`")
        data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        cfg._apply(data)
        return cfg

    def _apply(self, data: dict[str, Any]) -> None:
        if "start_url" in data:
            self.start_url = data["start_url"]
        report = data.get("report") or {}
        if isinstance(report, dict):
            # Support both the new keys and the legacy `report.output`.
            self.output = report.get("html_output", report.get("output", self.output))
            self.json_output = report.get("json_output", self.json_output)
        for section, target in (
            ("crawl", self.crawl),
            ("thresholds", self.thresholds),
            ("indexability", self.indexability),
        ):
            values = data.get(section) or {}
            for key, value in values.items():
                if hasattr(target, key):
                    setattr(target, key, value)

    def apply_overrides(self, **overrides: Any) -> None:
        """Apply non-None CLI overrides on top of whatever was loaded."""
        mapping = {
            "start_url": (self, "start_url"),
            "output": (self, "output"),
            "max_pages": (self.crawl, "max_pages"),
            "delay": (self.crawl, "delay"),
            "timeout": (self.crawl, "timeout"),
            "user_agent": (self.crawl, "user_agent"),
            "obey_robots": (self.crawl, "obey_robots"),
        }
        for name, value in overrides.items():
            if value is None or name not in mapping:
                continue
            obj, attr = mapping[name]
            setattr(obj, attr, value)
