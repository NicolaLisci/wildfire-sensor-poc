"""Background jobs for long computations.

One worker thread runs heavy jobs one at a time: on a small instance this
keeps memory bounded (Render free: 512 MB) and requests never time out.
"""
from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

HEAVY = threading.Lock()  # also taken by synchronous heavy endpoints


class Cancelled(Exception):
    pass


@dataclass
class Job:
    id: str
    kind: str
    status: str = "queued"  # queued | running | done | error | cancelled
    progress: dict = field(default_factory=dict)
    result: Any = None
    error: str | None = None
    created: float = field(default_factory=time.time)
    cancel: threading.Event = field(default_factory=threading.Event)

    def public(self) -> dict:
        return {"id": self.id, "kind": self.kind, "status": self.status, "progress": self.progress, "result": self.result, "error": self.error}


class JobManager:
    MAX_KEEP = 50

    def __init__(self):
        self.jobs: dict[str, Job] = {}
        self.q: queue.Queue[tuple[Job, Callable]] = queue.Queue()
        self._lock = threading.Lock()
        threading.Thread(target=self._work, daemon=True, name="sim-jobs").start()

    def submit(self, kind: str, fn: Callable[[Callable[[dict], None]], Any]) -> Job:
        job = Job(id=uuid.uuid4().hex[:12], kind=kind)
        with self._lock:
            self.jobs[job.id] = job
            for old in sorted(self.jobs.values(), key=lambda j: j.created)[: max(0, len(self.jobs) - self.MAX_KEEP)]:
                self.jobs.pop(old.id, None)
        self.q.put((job, fn))
        return job

    def get(self, job_id: str) -> Job | None:
        return self.jobs.get(job_id)

    def cancel(self, job_id: str) -> bool:
        job = self.jobs.get(job_id)
        if not job:
            return False
        job.cancel.set()
        if job.status == "queued":
            job.status = "cancelled"
        return True

    def _work(self):
        while True:
            job, fn = self.q.get()
            if job.cancel.is_set():
                job.status = "cancelled"
                continue
            job.status = "running"

            def progress(p: dict, job=job):
                if job.cancel.is_set():
                    raise Cancelled()
                job.progress = p

            try:
                with HEAVY:
                    job.result = fn(progress)
                job.status = "done"
            except Cancelled:
                job.status = "cancelled"
            except Exception as e:  # noqa: BLE001
                job.status, job.error = "error", f"{type(e).__name__}: {e}"


MANAGER = JobManager()
