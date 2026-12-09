"""Job and recurring-job tables."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from cmms.platform.kernel.db import (
    ActorMixin,
    Base,
    IdMixin,
    JsonDict,
    TenantMixin,
    TimestampMixin,
    UTCDateTime,
    VersionMixin,
    enum_col,
)

__all__ = ["Job", "JobStatus", "RecurringJob"]


class JobStatus(enum.StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    DEAD = "DEAD"
    CANCELLED = "CANCELLED"


class Job(Base, IdMixin, TenantMixin, TimestampMixin):
    """One unit of deferred work."""

    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_claim", "status", "run_at", "priority"),
        Index("ix_jobs_tenant_kind", "tenant_id", "kind", "status"),
        UniqueConstraint("tenant_id", "idempotency_key", name="uq_jobs_tenant_idempotency_key"),
    )

    kind: Mapped[str] = mapped_column(String(64), index=True)
    payload: Mapped[JsonDict] = mapped_column(default=dict)
    status: Mapped[JobStatus] = mapped_column(enum_col(JobStatus), default=JobStatus.QUEUED, nullable=False)
    run_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    priority: Mapped[int] = mapped_column(default=5)
    attempts: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(default=5)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    locked_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    result: Mapped[JsonDict | None] = mapped_column(nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class RecurringJob(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """A schedule that enqueues a job every ``interval_seconds``."""

    __tablename__ = "recurring_jobs"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_recurring_jobs_tenant_name"),)

    name: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(64))
    payload: Mapped[JsonDict] = mapped_column(default=dict)
    interval_seconds: Mapped[int] = mapped_column(default=60)
    next_run_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    max_attempts: Mapped[int] = mapped_column(default=3)
    priority: Mapped[int] = mapped_column(default=7)

    def as_dict(self) -> dict[str, Any]:  # pragma: no cover - diagnostics
        return {"name": self.name, "kind": self.kind, "interval_seconds": self.interval_seconds}
