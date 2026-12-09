"""Audit tables: immutable events plus the per-tenant chain head."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from cmms.platform.kernel.db import Base, IdMixin, JsonDict, TenantMixin, UTCDateTime

__all__ = ["AuditEvent", "AuditHead"]


class AuditHead(Base, TenantMixin):
    """Serialized sequence + last hash per tenant (one row lock per append)."""

    __tablename__ = "audit_head"

    tenant_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    last_seq: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    last_hash: Mapped[str] = mapped_column(String(64), default="0" * 64, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)


class AuditEvent(Base, IdMixin, TenantMixin):
    """One attributable mutation (CON-020).

    The table is append-only: the ORM blocks UPDATE/DELETE and PostgreSQL adds
    a trigger (see migrations).  ``entry_hash`` chains every row to its
    predecessor so tampering is detectable (CON-021).
    """

    __tablename__ = "audit_event"
    __table_args__ = (
        UniqueConstraint("tenant_id", "seq", name="uq_audit_event_tenant_seq"),
        Index("ix_audit_event_tenant_entity", "tenant_id", "entity_type", "entity_id"),
        Index("ix_audit_event_tenant_occurred", "tenant_id", "occurred_at"),
        Index("ix_audit_event_trace", "trace_id"),
    )

    seq: Mapped[int] = mapped_column(BigInteger, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)

    # attribution
    actor_type: Mapped[str] = mapped_column(String(16), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actor_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    on_behalf_of: Mapped[str | None] = mapped_column(String(64), nullable=True)
    delegation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    agent_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(16), default="api", nullable=False)

    # what changed
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    before: Mapped[JsonDict | None] = mapped_column(nullable=True)
    after: Mapped[JsonDict | None] = mapped_column(nullable=True)
    context: Mapped[JsonDict | None] = mapped_column(nullable=True)

    # tamper evidence
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)


# The audit table deliberately has no TimestampMixin: ``occurred_at`` is the
# single authoritative time and must not be rewritten by ORM onupdate hooks.
