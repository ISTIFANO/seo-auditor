"""Pydantic request/response models for the API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AuditRequest(BaseModel):
    """Parameters for starting an audit (mirrors the CLI options)."""

    url: str = Field(..., description="Start URL of a site you own, e.g. https://example.com")
    max_pages: int = Field(100, ge=1, le=5000)
    delay: float = Field(1.0, ge=0.0, le=60.0, description="Seconds between requests (rate limit)")
    timeout: float = Field(15.0, ge=1.0, le=120.0)
    user_agent: str | None = None
    obey_robots: bool = True


class Progress(BaseModel):
    crawled: int = 0
    last_url: str | None = None


class JobSummary(BaseModel):
    id: str
    url: str
    status: str  # pending | running | done | error
    created_at: str
    progress: Progress = Progress()
    error: str | None = None


class JobDetail(JobSummary):
    """Full job, including the audit result once finished."""

    result: dict | None = None
