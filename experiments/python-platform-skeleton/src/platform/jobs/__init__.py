"""Postgres-backed job queue and scheduler (ADR-0010, REQ-PLT-108).

At-least-once execution with idempotency keys, retry with backoff and
dead-lettering.  Handlers run under a system context for the job's tenant and
receive the job row so they can be idempotent.
"""

from cmms.platform.jobs.models import Job, JobStatus, RecurringJob
from cmms.platform.jobs.service import (
    JobContext,
    enqueue,
    register_handler,
    run_due,
    tick_recurring,
)

__all__ = [
    "Job",
    "JobContext",
    "JobStatus",
    "RecurringJob",
    "enqueue",
    "register_handler",
    "run_due",
    "tick_recurring",
]
