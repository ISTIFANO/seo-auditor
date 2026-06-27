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


@dataclass
class Thresholds:
    title_min: int = 10
    title_max: int = 60
    meta_description_min: int = 50
    meta_description_max: int = 160
    slow_page_seconds: float = 2.0
    heavy_page_kb: int = 500


@dataclass
class Config:
    start_url: str = ""
    output: str = "reports/seo-report.html"
    crawl: CrawlConfig = field(default_factory=CrawlConfig)
    thresholds: Thresholds = field(default_factory=Thresholds)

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
        if "report" in data and isinstance(data["report"], dict):
            self.output = data["report"].get("output", self.output)
        for section, target in (("crawl", self.crawl), ("thresholds", self.thresholds)):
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
