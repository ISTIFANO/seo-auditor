"""In-memory, thread-backed audit job manager.

Audits are blocking (rate-limited crawling with sleeps), so each one runs in a
worker thread. The HTTP layer just creates jobs and polls their status.
"""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from ..audit import run_audit
from ..config import Config
from ..report import render
from .serialize import report_to_dict


@dataclass
class Job:
    id: str
    url: str
    status: str = "pending"  # pending | running | done | error
    created_at: str = ""
    progress: dict = field(default_factory=lambda: {"crawled": 0, "last_url": None})
    result: dict | None = None
    report_html: str | None = None
    error: str | None = None

    def summary(self) -> dict:
        data = asdict(self)
        data.pop("result", None)
        data.pop("report_html", None)
        return data

    def detail(self) -> dict:
        data = asdict(self)
        data.pop("report_html", None)
        return data


class JobManager:
    def __init__(self, max_workers: int = 2) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="audit")

    def create(self, config: Config) -> Job:
        job = Job(
            id=uuid.uuid4().hex,
            url=config.start_url,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            self._jobs[job.id] = job
        self._executor.submit(self._run, job, config)
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self) -> list[Job]:
        with self._lock:
            return sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)

    # ── worker ───────────────────────────────────────────────────────────────
    def _run(self, job: Job, config: Config) -> None:
        job.status = "running"

        def on_page(page) -> None:
            job.progress["crawled"] += 1
            job.progress["last_url"] = page.url

        try:
            report = run_audit(config, on_page=on_page)
            job.result = report_to_dict(report)
            job.report_html = render(report)
            job.status = "done"
        except Exception as exc:  # noqa: BLE001 - surface any failure to the client
            job.error = f"{type(exc).__name__}: {exc}"
            job.status = "error"

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
