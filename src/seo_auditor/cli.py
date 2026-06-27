"""Command-line entry point for the SEO auditor."""

from __future__ import annotations

import argparse
import sys

from . import __version__, report as report_module
from .audit import run_audit
from .config import Config
from .models import AuditReport, Severity


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="seo-auditor",
        description="Audit the SEO health of a website you own.",
    )
    p.add_argument("url", nargs="?", help="Start URL, e.g. https://example.com")
    p.add_argument("-c", "--config", help="Path to a YAML config file")
    p.add_argument("-o", "--output", help="HTML report output path")
    p.add_argument("-m", "--max-pages", type=int, help="Max pages to crawl")
    p.add_argument("-d", "--delay", type=float,
                   help="Seconds between requests (rate limit)")
    p.add_argument("-t", "--timeout", type=float, help="Per-request timeout (s)")
    p.add_argument("--user-agent", help="User-Agent header to send")
    p.add_argument("--ignore-robots", action="store_true",
                   help="Crawl even if robots.txt disallows (your own site only)")
    p.add_argument("-q", "--quiet", action="store_true",
                   help="Don't print per-page progress")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _load_config(args: argparse.Namespace) -> Config:
    config = Config.load(args.config)
    config.apply_overrides(
        start_url=args.url,
        output=args.output,
        max_pages=args.max_pages,
        delay=args.delay,
        timeout=args.timeout,
        user_agent=args.user_agent,
        obey_robots=(False if args.ignore_robots else None),
    )
    return config


def _print_summary(report: AuditReport, output_path) -> None:
    print()
    print(f"  Domain        : {report.domain}")
    print(f"  Pages crawled : {len(report.pages)}")
    print(f"  Errors        : {report.count(Severity.ERROR)}")
    print(f"  Warnings      : {report.count(Severity.WARNING)}")
    print(f"  Notices       : {report.count(Severity.INFO)}")
    print(f"  Report        : {output_path}")
    print()


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = _load_config(args)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"Config error: {exc}", file=sys.stderr)
        return 2

    if not config.start_url:
        print("Error: no URL given. Pass one (e.g. seo-auditor https://example.com) "
              "or set start_url in your config.", file=sys.stderr)
        return 2

    def progress(page) -> None:
        if not args.quiet:
            status = page.error or page.status_code
            print(f"  [{status}] {page.url}")

    print(f"Auditing {config.start_url} "
          f"(max {config.crawl.max_pages} pages, {config.crawl.delay}s delay)…")
    try:
        report = run_audit(config, on_page=progress)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as exc:  # pragma: no cover - top-level safety net
        print(f"Audit failed: {exc}", file=sys.stderr)
        return 1

    path = report_module.write(report, config.output)
    _print_summary(report, path)
    # Non-zero exit if any hard errors were found (handy for CI).
    return 1 if report.count(Severity.ERROR) else 0


if __name__ == "__main__":
    raise SystemExit(main())
