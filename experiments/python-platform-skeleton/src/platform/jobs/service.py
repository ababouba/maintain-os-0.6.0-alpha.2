"""Job producer, runner and recurring scheduler."""

from __future__ import annotations

import logging
import socket
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cmms.platform.jobs.models import Job, JobStatus, RecurringJob
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ValidationError
from cmms.platform.kernel.time import utcnow

__all__ = ["JobContext", "enqueue", "handlers", "register_handler", "run_due", "tick_recurring"]

logger = logging.getLogger(__name__)

_BACKOFF_SECONDS = (10, 30, 120, 600, 1800)
_STALE_LOCK = timedelta(minutes=15)

Handler = Callable[["JobContext"], dict[str, Any] | None]
_handlers: dict[str, Handler] = {}


@dataclass(frozen=True, slots=True)
class JobContext:
    """Everything a handler needs."""

    session: Session
    job: Job
    tenant_id: uuid.UUID
    trace_id: str


def register_handler(kind: str, handler: Handler) -> None:
    _handlers[kind] = handler


def handlers() -> dict[str, Handler]:
    return dict(_handlers)


def enqueue(
    session: Session,
    kind: str,
    payload: dict[str, Any] | None = None,
    *,
    run_at: Any | None = None,
    tenant_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    max_attempts: int = 5,
    priority: int = 5,
    correlation_id: uuid.UUID | None = None,
) -> Job | None:
    """Schedule a job.  Returns ``None`` when the idempotency key already exists."""
    if kind not in _handlers:
        raise ValidationError(f"No handler registered for job kind '{kind}'.")
    request = ctx.current_context()
    resolved_tenant = tenant_id or request.tenant_id
    if resolved_tenant is None:
        raise ValidationError("Jobs require a tenant context.")
    job = Job(
        tenant_id=resolved_tenant,
        kind=kind,
        payload=payload or {},
        run_at=run_at or utcnow(),
        status=JobStatus.QUEUED,
        idempotency_key=idempotency_key,
        max_attempts=max_attempts,
        priority=priority,
        correlation_id=correlation_id,
        requested_by=request.principal.id if request.principal else None,
        trace_id=request.trace_id or None,
    )
    session.add(job)
    if idempotency_key is not None:
        try:
            with session.begin_nested():
                session.flush()
        except IntegrityError:
            return None
    return job


def _claim(session: Session, limit: int, worker_id: str) -> list[Job]:
    now = utcnow()
    stale_before = now - _STALE_LOCK
    stmt = (
        select(Job)
        .where(
            or_(Job.status == JobStatus.QUEUED, (Job.status == JobStatus.RUNNING) & (Job.locked_at < stale_before)),
            Job.run_at <= now,
        )
        .order_by(Job.priority.asc(), Job.run_at.asc(), Job.id.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    jobs = list(session.scalars(stmt))
    for job in jobs:
        job.status = JobStatus.RUNNING
        job.locked_at = now
        job.locked_by = worker_id
        job.attempts += 1
    session.commit()
    return jobs


def run_due(session: Session, *, limit: int = 20, worker_id: str | None = None) -> dict[str, int]:
    """Claim and execute due jobs.  Each job commits independently."""
    worker = worker_id or f"{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
    stats = {"claimed": 0, "succeeded": 0, "retried": 0, "dead": 0}
    for job in _claim(session, limit, worker):
        stats["claimed"] += 1
        handler = _handlers.get(job.kind)
        if handler is None:
            job.status = JobStatus.DEAD
            job.last_error = f"no handler for kind '{job.kind}'"
            session.commit()
            stats["dead"] += 1
            continue
        job_ctx = JobContext(
            session=session,
            job=job,
            tenant_id=job.tenant_id,
            trace_id=job.trace_id or uuid.uuid4().hex,
        )
        system = ctx.system_context(job.tenant_id, trace_id=job_ctx.trace_id, reason=f"job:{job.kind}")
        try:
            with ctx.scoped_context(system):
                result = handler(job_ctx)
            job.status = JobStatus.SUCCEEDED
            job.result = result or {}
            job.finished_at = utcnow()
            job.last_error = None
            session.commit()
            stats["succeeded"] += 1
        except Exception as exc:  # a failing job must never crash the worker
            session.rollback()
            job = session.get(Job, job.id)
            if job is None:  # pragma: no cover - deleted concurrently
                continue
            job.last_error = f"{type(exc).__name__}: {exc}"[:4000]
            if job.attempts >= job.max_attempts:
                job.status = JobStatus.DEAD
                job.finished_at = utcnow()
                stats["dead"] += 1
                logger.error("job dead-lettered", extra={"job_id": str(job.id), "kind": job.kind})
            else:
                delay = _BACKOFF_SECONDS[min(job.attempts - 1, len(_BACKOFF_SECONDS) - 1)]
                job.status = JobStatus.QUEUED
                job.run_at = utcnow() + timedelta(seconds=delay)
                stats["retried"] += 1
            session.commit()
    return stats


def tick_recurring(session: Session, *, now: Any | None = None) -> int:
    """Enqueue jobs for every due recurring schedule (cross-tenant)."""
    moment = now or utcnow()
    schedules = list(
        session.scalars(
            select(RecurringJob)
            .where(RecurringJob.is_active.is_(True), RecurringJob.next_run_at <= moment)
            .with_for_update(skip_locked=True)
            .execution_options(skip_tenant_filter=True)
        )
    )
    enqueued = 0
    for schedule in schedules:
        system = ctx.system_context(schedule.tenant_id, reason=f"recurring:{schedule.name}")
        with ctx.scoped_context(system):
            key = f"{schedule.name}:{schedule.next_run_at.isoformat()}"
            job = enqueue(
                session,
                schedule.kind,
                schedule.payload,
                run_at=schedule.next_run_at,
                tenant_id=schedule.tenant_id,
                idempotency_key=key,
                max_attempts=schedule.max_attempts,
                priority=schedule.priority,
            )
            if job is not None:
                enqueued += 1
        schedule.last_run_at = schedule.next_run_at
        schedule.next_run_at = schedule.next_run_at + timedelta(seconds=schedule.interval_seconds)
    if schedules:
        session.commit()
    return enqueued


def retry_dead(session: Session, job_ids: list[uuid.UUID]) -> int:
    """Move dead jobs back to the queue (replay tooling)."""
    rows = list(session.scalars(select(Job).where(Job.id.in_(job_ids), Job.status == JobStatus.DEAD)))
    for job in rows:
        job.status = JobStatus.QUEUED
        job.attempts = 0
        job.run_at = utcnow()
        job.last_error = None
    session.commit()
    return len(rows)
