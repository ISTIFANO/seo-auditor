"""FastAPI application exposing the SEO auditor."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from .. import __version__
from ..config import Config
from .jobs import JobManager
from .schemas import AuditRequest, JobDetail, JobSummary


def create_app() -> FastAPI:
    jobs = JobManager()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        jobs.shutdown()

    app = FastAPI(
        title="SEO Auditor API",
        version=__version__,
        description="Start SEO audits of sites you own and fetch their results.",
        lifespan=lifespan,
    )

    # Allow the Vite dev server (and any local origin) to call the API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.jobs = jobs

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "version": __version__}

    @app.post("/api/audits", response_model=JobSummary, status_code=201)
    def start_audit(req: AuditRequest) -> dict:
        config = Config()
        config.start_url = str(req.url)
        config.crawl.max_pages = req.max_pages
        config.crawl.delay = req.delay
        config.crawl.timeout = req.timeout
        config.crawl.obey_robots = req.obey_robots
        if req.user_agent:
            config.crawl.user_agent = req.user_agent
        job = jobs.create(config)
        return job.summary()

    @app.get("/api/audits", response_model=list[JobSummary])
    def list_audits() -> list[dict]:
        return [j.summary() for j in jobs.list()]

    @app.get("/api/audits/{job_id}", response_model=JobDetail)
    def get_audit(job_id: str) -> dict:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Audit not found")
        return job.detail()

    @app.get("/api/audits/{job_id}/report", response_class=HTMLResponse)
    def get_report(job_id: str) -> HTMLResponse:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Audit not found")
        if job.status != "done" or not job.report_html:
            raise HTTPException(status_code=409, detail=f"Audit is '{job.status}', no report yet")
        return HTMLResponse(content=job.report_html)

    return app


app = create_app()
