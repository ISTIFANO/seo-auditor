"""Convert an AuditReport into a JSON-serialisable dict for the API/frontend."""

from __future__ import annotations

from ..models import AuditReport, Severity


def report_to_dict(report: AuditReport) -> dict:
    pages = report.pages
    failed = sum(1 for p in pages if not p.ok)
    return {
        "domain": report.domain,
        "start_url": report.start_url,
        "started_at": report.started_at,
        "finished_at": report.finished_at,
        "summary": {
            "pages_crawled": len(pages),
            "errors": report.count(Severity.ERROR),
            "warnings": report.count(Severity.WARNING),
            "notices": report.count(Severity.INFO),
            "failed_requests": failed,
        },
        "keywords": report.keywords,
        "issues": [
            {
                "category": i.category,
                "severity": i.severity.value,
                "message": i.message,
                "url": i.url,
                "detail": i.detail,
            }
            for i in report.issues
        ],
        "pages": [
            {
                "url": p.url,
                "status_code": p.status_code,
                "ok": p.ok,
                "is_html": p.is_html,
                "load_time": round(p.load_time, 3),
                "size_bytes": p.size_bytes,
                "title": p.title,
                "has_title": bool(p.title),
                "meta_description": p.meta_description,
                "has_meta_description": bool(p.meta_description),
                "has_schema": p.has_schema,
                "schema_types": p.schema_types,
                "image_count": len(p.images),
                "images_missing_alt": sum(1 for img in p.images if img.alt is None),
                "internal_links": len(p.internal_links),
                "error": p.error,
            }
            for p in sorted(pages, key=lambda x: x.url)
        ],
    }
