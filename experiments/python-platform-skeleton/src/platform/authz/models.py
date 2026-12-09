"""Authorization rule tables: SoD policies and approval rules."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from cmms.platform.kernel.db import (
    ActorMixin,
    Base,
    IdMixin,
    JsonDict,
    JsonList,
    TenantMixin,
    TimestampMixin,
    VersionMixin,
)

__all__ = ["ApprovalRule", "SoDPolicy"]


class SoDPolicy(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Segregation-of-duties rule (REQ-SEC-006).

    ``conflicting_fields`` names attributes of the target entity that must not
    equal the acting principal (``created_by``, ``requested_by`` ...).
    """

    __tablename__ = "sod_policies"
    __table_args__ = (UniqueConstraint("tenant_id", "action", name="uq_sod_policies_tenant_action"),)

    action: Mapped[str] = mapped_column(String(128), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    conflicting_fields: Mapped[JsonList] = mapped_column(default=list)
    enabled: Mapped[bool] = mapped_column(default=True)
    override_roles: Mapped[JsonList] = mapped_column(default=list)
    require_reason_to_override: Mapped[bool] = mapped_column(default=True)


class ApprovalRule(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Configurable approval requirement (REQ-PLT-103).

    ``conditions`` supports ``min_amount``, ``max_amount``, ``criticalities``,
    ``site_ids``, ``work_types``, ``risk_levels`` and ``classifications``.
    """

    __tablename__ = "approval_rules"

    object_type: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[int] = mapped_column(default=100)
    conditions: Mapped[JsonDict] = mapped_column(default=dict)
    approver_roles: Mapped[JsonList] = mapped_column(default=list)
    approver_user_ids: Mapped[JsonList] = mapped_column(default=list)
    require_sod: Mapped[bool] = mapped_column(default=True)
    require_step_up: Mapped[bool] = mapped_column(default=False)
    escalation_hours: Mapped[int | None] = mapped_column(nullable=True)
    site_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sites.id", ondelete="CASCADE"), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
