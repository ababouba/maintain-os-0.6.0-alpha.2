"""Audit HTTP API: read, verify and export the tamper-evident trail."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.config import get_settings
from cmms.platform.audit import service
from cmms.platform.audit.models import AuditEvent
from cmms.platform.http.crud_router import AuditEventRead
from cmms.platform.http.deps import PermissionRoute, get_db, get_principal, requires
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.schemas import Page

__all__ = ["router"]

router = APIRouter(prefix="/platform/audit", tags=["platform:audit"], route_class=PermissionRoute)


class VerifyRequest(BaseModel):
    start_seq: int = Field(default=1, ge=1)


class ExportRequest(BaseModel):
    period_start: datetime
    period_end: datetime


@router.get("/events", response_model=Page[AuditEventRead], summary="List audit events")
@requires("platform.audit.read")
def list_events(
    entity_type: str | None = None,
    entity_id: str | None = None,
    action: str | None = None,
    actor_id: str | None = None,
    agent_id: str | None = None,
    trace_id: str | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
    after_seq: int | None = Query(None, description="Return entries with seq greater than this value."),
    limit: int = Query(100, ge=1, le=1000),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Page[Any]:
    stmt = select(AuditEvent)
    for column, value in (
        (AuditEvent.entity_type, entity_type),
        (AuditEvent.entity_id, entity_id),
        (AuditEvent.action, action),
        (AuditEvent.actor_id, actor_id),
        (AuditEvent.agent_id, agent_id),
        (AuditEvent.trace_id, trace_id),
    ):
        if value is not None:
            stmt = stmt.where(column == value)
    if occurred_from is not None:
        stmt = stmt.where(AuditEvent.occurred_at >= occurred_from)
    if occurred_to is not None:
        stmt = stmt.where(AuditEvent.occurred_at < occurred_to)
    if after_seq is not None:
        stmt = stmt.where(AuditEvent.seq > after_seq)
    stmt = stmt.order_by(AuditEvent.seq.asc()).limit(limit + 1)
    rows = list(session.scalars(stmt))
    has_more = len(rows) > limit
    rows = rows[:limit]
    return Page(items=rows, next_cursor=str(rows[-1].seq) if has_more and rows else None)


@router.post("/verify", summary="Verify the hash chain of the current tenant")
@requires("platform.audit.verify")
def verify(
    payload: VerifyRequest,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    result = service.verify_chain(session, ctx.require_tenant_id(), start_seq=payload.start_seq)
    return result.as_dict()


@router.post("/export", summary="Export a signed digest of the audit chain")
@requires("platform.audit.export")
def export(
    payload: ExportRequest,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    digest = service.export_digest(
        session,
        ctx.require_tenant_id(),
        period_start=payload.period_start,
        period_end=payload.period_end,
        signing_key=get_settings().jwt_secret,
    )
    return digest


@router.get("/events/{event_id}", response_model=AuditEventRead, summary="Get one audit event")
@requires("platform.audit.read")
def get_event(
    event_id: uuid.UUID,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Any:
    event = session.get(AuditEvent, event_id)
    if event is None:
        from cmms.platform.kernel.errors import NotFoundError

        raise NotFoundError("audit_event", event_id)
    return event
