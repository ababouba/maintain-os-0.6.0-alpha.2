"""Outbox producer and relay."""

from __future__ import annotations

import logging
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from cmms.platform.kernel import context as ctx
from cmms.platform.kernel import events as bus
from cmms.platform.kernel.errors import ValidationError
from cmms.platform.kernel.time import utcnow
from cmms.platform.outbox.models import OutboxEvent

__all__ = ["MAX_ATTEMPTS", "publish", "relay", "replay_dead_letters"]

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 8
_BACKOFF_SECONDS = (5, 15, 60, 300, 900, 3600, 7200)


def publish(
    session: Session,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: str | uuid.UUID,
    payload: dict[str, Any],
    tenant_id: uuid.UUID | None = None,
    correlation_id: uuid.UUID | None = None,
) -> OutboxEvent:
    """Enqueue a domain event in the caller's transaction."""
    request = ctx.current_context()
    resolved_tenant = tenant_id or request.tenant_id
    if resolved_tenant is None:
        raise ValidationError("Domain events require a tenant context.")
    row = OutboxEvent(
        tenant_id=resolved_tenant,
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=str(aggregate_id),
        payload=payload,
        occurred_at=utcnow(),
        trace_id=request.trace_id or None,
        actor_id=str(request.principal.id) if request.principal else None,
        correlation_id=correlation_id,
    )
    session.add(row)
    return row


def _claim(session: Session, limit: int, now: Any) -> list[OutboxEvent]:
    stmt = (
        select(OutboxEvent)
        .where(
            OutboxEvent.published_at.is_(None),
            OutboxEvent.dead_lettered_at.is_(None),
            or_(OutboxEvent.next_attempt_at.is_(None), OutboxEvent.next_attempt_at <= now),
        )
        .order_by(OutboxEvent.occurred_at.asc(), OutboxEvent.id.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    return list(session.scalars(stmt))


def relay(session: Session, *, limit: int = 100) -> dict[str, int]:
    """Deliver pending events.  Returns counters for observability.

    Each event is committed individually so one poisoned event cannot block
    the queue.  Handlers run under a system context carrying the original
    tenant and trace id.
    """
    now = utcnow()
    claimed = _claim(session, limit, now)
    stats = {"claimed": len(claimed), "published": 0, "retried": 0, "dead_lettered": 0}
    for row in claimed:
        event = bus.DomainEvent(
            id=row.id,
            event_type=row.event_type,
            aggregate_type=row.aggregate_type,
            aggregate_id=row.aggregate_id,
            tenant_id=row.tenant_id,
            payload=row.payload,
            occurred_at=row.occurred_at,
            trace_id=row.trace_id,
            actor_id=row.actor_id,
        )
        system = ctx.system_context(
            row.tenant_id, trace_id=row.trace_id or uuid.uuid4().hex, reason=f"event:{row.event_type}"
        )
        try:
            with ctx.scoped_context(system):
                bus.dispatch(event)
        except Exception as exc:  # handler failure: retry with backoff
            row.attempts += 1
            row.last_error = f"{type(exc).__name__}: {exc}"[:2000]
            if row.attempts >= MAX_ATTEMPTS:
                row.dead_lettered_at = utcnow()
                stats["dead_lettered"] += 1
                logger.error(
                    "outbox event dead-lettered", extra={"event_id": str(row.id), "event_type": row.event_type}
                )
            else:
                delay = _BACKOFF_SECONDS[min(row.attempts - 1, len(_BACKOFF_SECONDS) - 1)]
                row.next_attempt_at = utcnow() + timedelta(seconds=delay)
                stats["retried"] += 1
            session.commit()
            continue
        row.published_at = utcnow()
        row.attempts += 1
        row.last_error = None
        session.commit()
        stats["published"] += 1
    return stats


def replay_dead_letters(session: Session, *, event_ids: list[uuid.UUID] | None = None, limit: int = 100) -> int:
    """Move dead-lettered events back into the queue (replay tooling)."""
    stmt = select(OutboxEvent).where(OutboxEvent.dead_lettered_at.is_not(None))
    if event_ids:
        stmt = stmt.where(OutboxEvent.id.in_(event_ids))
    stmt = stmt.limit(limit).with_for_update(skip_locked=True)
    rows = list(session.scalars(stmt))
    for row in rows:
        row.dead_lettered_at = None
        row.next_attempt_at = None
        row.attempts = 0
        row.last_error = None
    session.commit()
    return len(rows)
