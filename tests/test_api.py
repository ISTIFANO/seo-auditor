"""End-to-end test of the FastAPI layer (audit engine mocked, no network)."""

from __future__ import annotations

import time

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from seo_auditor.api.app import create_app  # noqa: E402
from seo_auditor.models import AuditReport, Issue, Page, Severity  # noqa: E402


def _fake_run_audit(config, on_page=None):
    page = Page(url=config.start_url, status_code=200, content_type="text/html",
                title="Home", schema_types=["Organization"])
    if on_page:
        on_page(page)
    report = AuditReport(domain="example.com", start_url=config.start_url,
                         started_at="t0", finished_at="t1")
    report.pages = [page]
    report.add(Issue("Titles & meta", Severity.ERROR, "Missing <title> tag", config.start_url))
    return report


def _wait_done(client, job_id, attempts=100):
    for _ in range(attempts):
        data = client.get(f"/api/audits/{job_id}").json()
        if data["status"] in ("done", "error"):
            return data
        time.sleep(0.02)
    raise AssertionError("job never finished")


def test_full_audit_flow(monkeypatch):
    monkeypatch.setattr("seo_auditor.api.jobs.run_audit", _fake_run_audit)
    client = TestClient(create_app())

    assert client.get("/api/health").json()["status"] == "ok"

    res = client.post("/api/audits", json={"url": "https://example.com", "delay": 0})
    assert res.status_code == 201
    job_id = res.json()["id"]

    data = _wait_done(client, job_id)
    assert data["status"] == "done"
    assert data["result"]["summary"]["errors"] == 1
    assert data["result"]["pages"][0]["has_schema"] is True

    report = client.get(f"/api/audits/{job_id}/report")
    assert report.status_code == 200
    assert "example.com" in report.text

    assert client.get("/api/audits/does-not-exist").status_code == 404


def test_validation_rejects_bad_params(monkeypatch):
    monkeypatch.setattr("seo_auditor.api.jobs.run_audit", _fake_run_audit)
    client = TestClient(create_app())
    res = client.post("/api/audits", json={"url": "https://example.com", "max_pages": 0})
    assert res.status_code == 422  # max_pages must be >= 1
