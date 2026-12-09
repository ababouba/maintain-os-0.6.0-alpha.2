"""HTTP API for jobs, the outbox and state-machine definitions."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform.http.crud_router import build_crud_router
from cmms.platform.http.deps import PermissionRoute, get_db, get_principal, requires
from cmms.platform.jobs import service as jobs_service
from cmms.platform.jobs.models import Job, JobStatus, RecurringJob
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.crud import CrudConfig, CrudService
from cmms.platform.kernel.errors import NotFoundError
from cmms.platform.kernel.schemas import FieldOverride, SchemaSpec, make_schemas
from cmms.platform.outbox import service as outbox_service
from cmms.platform.outbox.models import OutboxEvent
from cmms.platform.workflow.engine import engine
from cmms.platform.workflow.models import WorkflowDefinition

__all__ = ["router"]

router = APIRouter(prefix="/platform", tags=["platform:operations"], route_class=PermissionRoute)


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------
class JobRead(BaseModel):
    id: uuid.UUID
    kind: str
    status: JobStatus
    run_at: Any
    priority: int
    attempts: int
    max_attempts: int
    last_error: str | None
    result: dict[str, Any] | None
    payload: dict[str, Any]
    created_at: Any
    finished_at: Any

    model_config = {"from_attributes": True}


class RecurringJobCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    kind: str
    payload: dict[str, Any] = Field(default_factory=dict)
    interval_seconds: int = Field(default=60, ge=5, le=86_400 * 30)
    is_active: bool = True
    max_attempts: int = Field(default=3, ge=1, le=20)
    priority: int = Field(default=7, ge=1, le=10)


@router.get("/jobs", response_model=list[JobRead], summary="List jobs")
@requires("platform.job.read")
def list_jobs(
    kind: str | None = None,
    status: JobStatus | None = None,
    limit: int = Query(100, ge=1, le=500),
    _principal: ctx.Principal = Depends(get_principal),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> list[Job]:
    stmt = select(Job).order_by(Job.created_at.desc()).limit(limit)
    if kind:
        stmt = stmt.where(Job.kind == kind)
    if status:
        stmt = stmt.where(Job.status == status)
    return list(session.scalars(stmt))


@router.get("/jobs/kinds", summary="Registered job kinds")
@requires("platform.job.read")
def job_kinds() -> list[str]:
    return sorted(jobs_service.handlers())


@router.post("/jobs/{job_id}/retry", summary="Retry a dead-lettered job")
@requires("platform.job.update")
def retry_job(
    job_id: uuid.UUID,
    _principal: ctx.Principal = Depends(get_principal),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    retried = jobs_service.retry_dead(session, [job_id])
    if retried == 0:
        raise NotFoundError("dead job", job_id)
    return {"retried": retried}


@router.post("/jobs/run-due", summary="Run due jobs now (operator action)")
@requires("platform.job.update")
def run_due_now(
    limit: int = Query(20, ge=1, le=200),
    _principal: ctx.Principal = Depends(get_principal),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    return jobs_service.run_due(session, limit=limit)


recurring_schemas = make_schemas(SchemaSpec(model=RecurringJob, name="RecurringJob"))
recurring_service = CrudService(
    CrudConfig(
        model=RecurringJob,
        schemas=recurring_schemas,
        prefix="recurring-jobs",
        tag="platform:operations",
        permission="platform.job",
        search_fields=("name", "kind"),
        filter_fields=("kind", "is_active"),
        default_order="name",
    )
)
router.include_router(build_crud_router(recurring_service.config, recurring_service))


# ---------------------------------------------------------------------------
# Outbox
# ---------------------------------------------------------------------------
@router.get("/outbox", summary="List outbox events")
@requires("platform.outbox.read")
def list_outbox(
    event_type: str | None = None,
    pending_only: bool = False,
    dead_only: bool = False,
    limit: int = Query(100, ge=1, le=1000),
    _principal: ctx.Principal = Depends(get_principal),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    stmt = select(OutboxEvent).order_by(OutboxEvent.occurred_at.desc()).limit(limit)
    if event_type:
        stmt = stmt.where(OutboxEvent.event_type == event_type)
    if pending_only:
        stmt = stmt.where(OutboxEvent.published_at.is_(None), OutboxEvent.dead_lettered_at.is_(None))
    if dead_only:
        stmt = stmt.where(OutboxEvent.dead_lettered_at.is_not(None))
    return [
        {
            "id": str(row.id),
            "event_type": row.event_type,
            "aggregate_type": row.aggregate_type,
            "aggregate_id": row.aggregate_id,
            "occurred_at": row.occurred_at.isoformat(),
            "published_at": row.published_at.isoformat() if row.published_at else None,
            "attempts": row.attempts,
            "last_error": row.last_error,
            "dead_lettered_at": row.dead_lettered_at.isoformat() if row.dead_lettered_at else None,
            "trace_id": row.trace_id,
        }
        for row in session.scalars(stmt)
    ]


class OutboxReplayRequest(BaseModel):
    event_ids: list[uuid.UUID] | None = None
    limit: int = Field(default=100, ge=1, le=1000)


@router.post("/outbox/replay", summary="Replay dead-lettered outbox events")
@requires("platform.outbox.update")
def replay_outbox(
    payload: OutboxReplayRequest,
    _principal: ctx.Principal = Depends(get_principal),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    return {"replayed": outbox_service.replay_dead_letters(session, event_ids=payload.event_ids, limit=payload.limit)}


@router.post("/outbox/relay", summary="Relay pending outbox events now")
@requires("platform.outbox.update")
def relay_now(
    limit: int = Query(100, ge=1, le=1000),
    _principal: ctx.Principal = Depends(get_principal),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    return outbox_service.relay(session, limit=limit)


# ---------------------------------------------------------------------------
# Workflows
# ---------------------------------------------------------------------------
workflow_schemas = make_schemas(
    SchemaSpec(
        model=WorkflowDefinition,
        name="WorkflowDefinition",
        fields={"patch": FieldOverride(type=dict[str, Any])},
    )
)
workflow_service = CrudService(
    CrudConfig(
        model=WorkflowDefinition,
        schemas=workflow_schemas,
        prefix="workflow-definitions",
        tag="platform:operations",
        permission="platform.workflow",
        search_fields=("name", "machine"),
        filter_fields=("machine", "is_active", "site_id", "work_type"),
        default_order="machine",
    )
)
router.include_router(build_crud_router(workflow_service.config, workflow_service))


@router.get("/workflows", summary="List state machines")
@requires("platform.workflow.read")
def list_machines() -> list[dict[str, Any]]:
    return [definition.as_dict() for definition in engine.machines().values()]


@router.get("/workflows/{machine}", summary="Get one state machine")
@requires("platform.workflow.read")
def get_machine(machine: str) -> dict[str, Any]:
    return engine.machine(machine).as_dict()
