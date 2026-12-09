"""Audit service: hash-chained append, verification and signed digest export."""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cmms.platform.audit.models import AuditEvent, AuditHead
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ForbiddenError, ValidationError
from cmms.platform.kernel.time import utcnow

__all__ = ["AuditVerification", "compute_entry_hash", "export_digest", "record", "verify_chain"]

GENESIS_HASH = "0" * 64


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def compute_entry_hash(
    *,
    prev_hash: str,
    tenant_id: uuid.UUID,
    seq: int,
    occurred_at: datetime,
    actor_type: str,
    actor_id: str | None,
    on_behalf_of: str | None,
    delegation_id: str | None,
    agent_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str,
    reason: str | None,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
    trace_id: str | None,
) -> str:
    """Deterministic SHA-256 over the canonical form of an audit entry."""
    material = "|".join(
        [
            prev_hash,
            str(tenant_id),
            str(seq),
            occurred_at.isoformat(),
            actor_type,
            actor_id or "",
            on_behalf_of or "",
            delegation_id or "",
            agent_id or "",
            action,
            entity_type,
            entity_id,
            reason or "",
            _canonical(before),
            _canonical(after),
            trace_id or "",
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _lock_head(session: Session, tenant_id: uuid.UUID) -> AuditHead:
    head = session.get(AuditHead, tenant_id, with_for_update=True)
    if head is not None:
        return head
    head = AuditHead(tenant_id=tenant_id, last_seq=0, last_hash=GENESIS_HASH, updated_at=utcnow())
    session.add(head)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError:  # another transaction created the head first
        session.expire(head)
        head = session.get(AuditHead, tenant_id, with_for_update=True)
        if head is None:  # pragma: no cover - extremely unlikely
            raise
    return head


def record(
    session: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str | uuid.UUID,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    reason: str | None = None,
    context: dict[str, Any] | None = None,
    occurred_at: datetime | None = None,
) -> AuditEvent:
    """Append one audit entry for the active context.

    The entry is written in the caller's transaction: if the business change
    rolls back, its audit entry rolls back with it (no phantom audit rows).
    """
    request = ctx.current_context()
    tenant_id = request.tenant_id
    if tenant_id is None:
        raise ValidationError("Audit entries require a tenant context.")
    attribution = request.attribution()
    if reason is not None:
        attribution["reason"] = reason
    timestamp = occurred_at or utcnow()
    head = _lock_head(session, tenant_id)
    seq = head.last_seq + 1
    prev_hash = head.last_hash
    entry_hash = compute_entry_hash(
        prev_hash=prev_hash,
        tenant_id=tenant_id,
        seq=seq,
        occurred_at=timestamp,
        actor_type=attribution["actor_type"],
        actor_id=attribution["actor_id"],
        on_behalf_of=attribution["on_behalf_of"],
        delegation_id=attribution["delegation_id"],
        agent_id=attribution["agent_id"],
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        reason=attribution["reason"],
        before=before,
        after=after,
        trace_id=attribution["trace_id"],
    )
    entry = AuditEvent(
        tenant_id=tenant_id,
        seq=seq,
        occurred_at=timestamp,
        actor_type=attribution["actor_type"],
        actor_id=attribution["actor_id"],
        actor_name=attribution["actor_name"],
        on_behalf_of=attribution["on_behalf_of"],
        delegation_id=attribution["delegation_id"],
        agent_id=attribution["agent_id"],
        agent_version=attribution["agent_version"],
        trace_id=attribution["trace_id"],
        source=attribution["source"],
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        reason=attribution["reason"],
        before=before,
        after=after,
        context=context,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    session.add(entry)
    head.last_seq = seq
    head.last_hash = entry_hash
    head.updated_at = timestamp
    return entry


@dataclass(frozen=True, slots=True)
class AuditVerification:
    """Result of verifying one tenant's hash chain."""

    tenant_id: uuid.UUID
    ok: bool
    checked: int
    first_bad_seq: int | None = None
    reason: str | None = None
    head_hash: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": str(self.tenant_id),
            "ok": self.ok,
            "checked": self.checked,
            "first_bad_seq": self.first_bad_seq,
            "reason": self.reason,
            "head_hash": self.head_hash,
        }


def verify_chain(session: Session, tenant_id: uuid.UUID, *, start_seq: int = 1) -> AuditVerification:
    """Recompute every hash in order and detect gaps, edits and deletions."""
    stmt = (
        select(AuditEvent)
        .where(AuditEvent.tenant_id == tenant_id, AuditEvent.seq >= start_seq)
        .order_by(AuditEvent.seq.asc())
        .execution_options(skip_tenant_filter=True)
    )
    previous_seq = start_seq - 1
    previous_hash = GENESIS_HASH
    if start_seq > 1:
        prior = session.execute(
            select(AuditEvent)
            .where(AuditEvent.tenant_id == tenant_id, AuditEvent.seq == start_seq - 1)
            .execution_options(skip_tenant_filter=True)
        ).scalar_one_or_none()
        if prior is None:
            return AuditVerification(tenant_id, False, 0, start_seq - 1, "missing predecessor")
        previous_hash = prior.entry_hash
    checked = 0
    for entry in session.scalars(stmt):
        if entry.seq != previous_seq + 1:
            return AuditVerification(tenant_id, False, checked, entry.seq, "sequence gap")
        if entry.prev_hash != previous_hash:
            return AuditVerification(tenant_id, False, checked, entry.seq, "broken chain link")
        expected = compute_entry_hash(
            prev_hash=entry.prev_hash,
            tenant_id=entry.tenant_id,
            seq=entry.seq,
            occurred_at=entry.occurred_at,
            actor_type=entry.actor_type,
            actor_id=entry.actor_id,
            on_behalf_of=entry.on_behalf_of,
            delegation_id=entry.delegation_id,
            agent_id=entry.agent_id,
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            reason=entry.reason,
            before=entry.before,
            after=entry.after,
            trace_id=entry.trace_id,
        )
        if not hmac.compare_digest(expected, entry.entry_hash):
            return AuditVerification(tenant_id, False, checked, entry.seq, "entry hash mismatch")
        previous_seq = entry.seq
        previous_hash = entry.entry_hash
        checked += 1
    head = session.get(AuditHead, tenant_id)
    if head is not None and head.last_seq != previous_seq:
        return AuditVerification(tenant_id, False, checked, head.last_seq, "head sequence mismatch")
    if head is not None and head.last_hash != previous_hash:
        return AuditVerification(tenant_id, False, checked, head.last_seq, "head hash mismatch")
    return AuditVerification(tenant_id, True, checked, None, None, previous_hash)


def export_digest(
    session: Session,
    tenant_id: uuid.UUID,
    *,
    period_start: datetime,
    period_end: datetime,
    signing_key: str,
) -> dict[str, Any]:
    """Return a signed digest of the chain state for the period (CON-021).

    The signature is an HMAC-SHA256 with the deployment signing key; the
    export is meant to be anchored in WORM storage by the operator.
    """
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.tenant_id == tenant_id,
            AuditEvent.occurred_at >= period_start,
            AuditEvent.occurred_at < period_end,
        )
        .order_by(AuditEvent.seq.asc())
        .execution_options(skip_tenant_filter=True)
    )
    entries = list(session.scalars(stmt))
    payload = {
        "tenant_id": str(tenant_id),
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat(),
        "count": len(entries),
        "first_seq": entries[0].seq if entries else None,
        "last_seq": entries[-1].seq if entries else None,
        "first_prev_hash": entries[0].prev_hash if entries else None,
        "head_hash": entries[-1].entry_hash if entries else None,
        "algorithm": "SHA-256 chain, HMAC-SHA256 signature",
    }
    signature = hmac.new(signing_key.encode("utf-8"), _canonical(payload).encode("utf-8"), hashlib.sha256).hexdigest()
    return {**payload, "signature": signature}


# ---------------------------------------------------------------------------
# Immutability (ORM layer; PostgreSQL adds a trigger on top)
# ---------------------------------------------------------------------------
@event.listens_for(AuditEvent, "before_update")
def _block_update(_mapper: Any, _connection: Any, _target: AuditEvent) -> None:
    raise ForbiddenError("Audit events are append-only and cannot be modified.")


@event.listens_for(AuditEvent, "before_delete")
def _block_delete(_mapper: Any, _connection: Any, _target: AuditEvent) -> None:
    raise ForbiddenError("Audit events are append-only and cannot be deleted.")
