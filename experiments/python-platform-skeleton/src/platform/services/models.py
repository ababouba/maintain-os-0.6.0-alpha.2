"""Tables for the shared platform services (REQ-PLT-105..123)."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import BigInteger, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from cmms.platform.kernel.db import (
    ActorMixin,
    Base,
    IdMixin,
    JsonDict,
    JsonList,
    TenantMixin,
    TimestampMixin,
    UTCDateTime,
    VersionMixin,
    enum_col,
)

__all__ = [
    "Attachment",
    "Calendar",
    "CodeMapping",
    "CodeSet",
    "CodeValue",
    "Comment",
    "CustomFieldDefinition",
    "FeatureFlag",
    "ImportJob",
    "LineageRecord",
    "NumberSequence",
    "RetentionPolicy",
    "ScanStatus",
    "SearchIndex",
    "Setting",
    "SettingScope",
    "Tag",
    "Watcher",
    "Webhook",
    "WebhookDelivery",
]


class SettingScope(enum.StrEnum):
    PLATFORM = "PLATFORM"
    TENANT = "TENANT"
    SITE = "SITE"
    ASSET_CLASS = "ASSET_CLASS"
    ROLE = "ROLE"
    USER = "USER"


class ScanStatus(enum.StrEnum):
    PENDING = "PENDING"
    CLEAN = "CLEAN"
    INFECTED = "INFECTED"
    FAILED = "FAILED"


class Setting(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """A configured value at one scope level (REQ-PLT-113)."""

    __tablename__ = "settings"
    __table_args__ = (
        UniqueConstraint("tenant_id", "scope_type", "scope_id", "key", name="uq_settings_scope_key"),
        Index("ix_settings_tenant_key", "tenant_id", "key"),
    )

    key: Mapped[str] = mapped_column(String(32))  # SET-<AREA>-<NNN>
    scope_type: Mapped[SettingScope] = mapped_column(enum_col(SettingScope), default=SettingScope.TENANT)
    scope_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    value: Mapped[JsonDict] = mapped_column(default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class FeatureFlag(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Feature flag or kill switch with audit (REQ-PLT-114)."""

    __tablename__ = "feature_flags"
    __table_args__ = (
        UniqueConstraint("tenant_id", "key", "scope_type", "scope_id", name="uq_feature_flags_key_scope"),
    )

    key: Mapped[str] = mapped_column(String(64), index=True)
    enabled: Mapped[bool] = mapped_column(default=False)
    default_enabled: Mapped[bool] = mapped_column(default=False)
    scope_type: Mapped[SettingScope] = mapped_column(enum_col(SettingScope), default=SettingScope.TENANT)
    scope_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_kill_switch: Mapped[bool] = mapped_column(default=False)


class CustomFieldDefinition(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Versioned custom field on a major entity (REQ-PLT-105)."""

    __tablename__ = "custom_field_definitions"
    __table_args__ = (UniqueConstraint("tenant_id", "entity_type", "key", name="uq_custom_fields_entity_key"),)

    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    key: Mapped[str] = mapped_column(String(64))
    labels: Mapped[JsonDict] = mapped_column(default=dict)  # {"en": "...", "zh-Hans": "...", "ar": "..."}
    field_type: Mapped[str] = mapped_column(String(16), default="TEXT")
    required: Mapped[bool] = mapped_column(default=False)
    options: Mapped[JsonList] = mapped_column(default=list)
    validation: Mapped[JsonDict] = mapped_column(default=dict)
    default_value: Mapped[JsonDict | None] = mapped_column(nullable=True)
    classification: Mapped[str] = mapped_column(String(32), default="internal")
    is_active: Mapped[bool] = mapped_column(default=True)
    version_number: Mapped[int] = mapped_column(default=1)


class Tag(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """Free tag on any primary entity (REQ-PLT-106)."""

    __tablename__ = "tags"
    __table_args__ = (
        UniqueConstraint("tenant_id", "entity_type", "entity_id", "tag", name="uq_tags_entity_tag"),
        Index("ix_tags_entity", "tenant_id", "entity_type", "entity_id"),
    )

    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[uuid.UUID] = mapped_column()
    tag: Mapped[str] = mapped_column(String(64), index=True)


class Comment(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """Comment or note on any primary entity, with @mentions."""

    __tablename__ = "comments"
    __table_args__ = (Index("ix_comments_entity", "tenant_id", "entity_type", "entity_id"),)

    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[uuid.UUID] = mapped_column()
    body: Mapped[str] = mapped_column(Text)
    mentions: Mapped[JsonList] = mapped_column(default=list)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    is_edited: Mapped[bool] = mapped_column(default=False)
    edited_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    classification: Mapped[str] = mapped_column(String(32), default="internal")
    is_deleted: Mapped[bool] = mapped_column(default=False)


class Watcher(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """A user watching changes on an entity."""

    __tablename__ = "watchers"
    __table_args__ = (
        UniqueConstraint("tenant_id", "entity_type", "entity_id", "user_id", name="uq_watchers_entity_user"),
    )

    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[uuid.UUID] = mapped_column()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class Attachment(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """File metadata; bytes live in content-addressed storage (REQ-PLT-109)."""

    __tablename__ = "attachments"
    __table_args__ = (Index("ix_attachments_entity", "tenant_id", "entity_type", "entity_id"),)

    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[uuid.UUID] = mapped_column()
    file_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(128))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    storage_key: Mapped[str] = mapped_column(String(255))
    scan_status: Mapped[ScanStatus] = mapped_column(enum_col(ScanStatus), default=ScanStatus.PENDING)
    scanned_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    classification: Mapped[str] = mapped_column(String(32), default="internal")
    document_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_deleted: Mapped[bool] = mapped_column(default=False)


class Calendar(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Site calendar with shifts, holidays and effective dating (REQ-PLT-110)."""

    __tablename__ = "calendars"

    site_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("sites.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128))
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    workdays: Mapped[JsonList] = mapped_column(default=lambda: [0, 1, 2, 3, 4])  # Monday=0
    shifts: Mapped[JsonList] = mapped_column(default=list)  # [{"name": "Day", "start": "07:00", "end": "15:00"}]
    holidays: Mapped[JsonList] = mapped_column(default=list)  # [{"date": "2026-01-01", "name": "New Year"}]
    effective_from: Mapped[date | None] = mapped_column(nullable=True)
    effective_to: Mapped[date | None] = mapped_column(nullable=True)
    is_default: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)


class CodeSet(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Controlled vocabulary with versions (REQ-PLT-112)."""

    __tablename__ = "code_sets"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_code_sets_tenant_code"),)

    code: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    version_number: Mapped[int] = mapped_column(default=1)
    effective_from: Mapped[date | None] = mapped_column(nullable=True)
    effective_to: Mapped[date | None] = mapped_column(nullable=True)
    is_system: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)


class CodeValue(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """One value of a code set with localized labels and external mappings."""

    __tablename__ = "code_values"
    __table_args__ = (UniqueConstraint("tenant_id", "code_set_id", "code", name="uq_code_values_set_code"),)

    code_set_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("code_sets.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(64))
    labels: Mapped[JsonDict] = mapped_column(default=dict)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    effective_from: Mapped[date | None] = mapped_column(nullable=True)
    effective_to: Mapped[date | None] = mapped_column(nullable=True)
    attributes: Mapped[JsonDict] = mapped_column(default=dict)


class CodeMapping(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """Mapping of a code value to an external system code."""

    __tablename__ = "code_mappings"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code_value_id", "external_system", name="uq_code_mappings_value_system"),
    )

    code_value_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("code_values.id", ondelete="CASCADE"), index=True)
    external_system: Mapped[str] = mapped_column(String(64))
    external_code: Mapped[str] = mapped_column(String(128))
    external_name: Mapped[str | None] = mapped_column(String(255), nullable=True)


class NumberSequence(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Number sequence per object type, site and year (REQ-PLT-120)."""

    __tablename__ = "number_sequences"
    __table_args__ = (
        UniqueConstraint("tenant_id", "entity_type", "site_id", "year", name="uq_number_sequences_scope"),
    )

    entity_type: Mapped[str] = mapped_column(String(64))
    site_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    year: Mapped[int] = mapped_column(default=0)  # 0 = never reset
    prefix: Mapped[str] = mapped_column(String(32), default="")
    next_value: Mapped[int] = mapped_column(default=1)
    padding: Mapped[int] = mapped_column(default=5)
    gap_policy: Mapped[str] = mapped_column(String(16), default="ALLOW_GAPS")
    is_active: Mapped[bool] = mapped_column(default=True)


class SearchIndex(Base, IdMixin, TenantMixin, TimestampMixin):
    """Language-aware search index row (REQ-PLT-107)."""

    __tablename__ = "search_index"
    __table_args__ = (
        UniqueConstraint("tenant_id", "entity_type", "entity_id", name="uq_search_index_entity"),
        Index("ix_search_index_tenant_type", "tenant_id", "entity_type"),
    )

    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[uuid.UUID] = mapped_column()
    title: Mapped[str] = mapped_column(String(512))
    content: Mapped[str] = mapped_column(Text)
    content_norm: Mapped[str] = mapped_column(Text)
    locale: Mapped[str] = mapped_column(String(16), default="en")
    classification: Mapped[str] = mapped_column(String(32), default="internal")
    site_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    extra: Mapped[JsonDict] = mapped_column(default=dict)


class Webhook(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Outbound webhook subscription (REQ-PLT-116)."""

    __tablename__ = "webhooks"

    name: Mapped[str] = mapped_column(String(128))
    url: Mapped[str] = mapped_column(String(1024))
    secret: Mapped[str] = mapped_column(String(255))
    events: Mapped[JsonList] = mapped_column(default=list)  # patterns, e.g. "orders.*"
    headers: Mapped[JsonDict] = mapped_column(default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)
    max_retries: Mapped[int] = mapped_column(default=5)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_failure_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class WebhookDelivery(Base, IdMixin, TenantMixin, TimestampMixin):
    """One delivery attempt chain for one event."""

    __tablename__ = "webhook_deliveries"
    __table_args__ = (Index("ix_webhook_deliveries_status", "tenant_id", "status", "next_attempt_at"),)

    webhook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("webhooks.id", ondelete="CASCADE"), index=True)
    event_id: Mapped[uuid.UUID] = mapped_column()
    event_type: Mapped[str] = mapped_column(String(128))
    payload: Mapped[JsonDict] = mapped_column(default=dict)
    status: Mapped[str] = mapped_column(String(16), default="PENDING")
    attempts: Mapped[int] = mapped_column(default=0)
    response_status: Mapped[int | None] = mapped_column(nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_attempt_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class LineageRecord(Base, IdMixin, TenantMixin, TimestampMixin):
    """Where a change came from (REQ-PLT-123)."""

    __tablename__ = "lineage_records"
    __table_args__ = (Index("ix_lineage_target", "tenant_id", "target_type", "target_id"),)

    source_type: Mapped[str] = mapped_column(String(32))  # IMPORT | INTEGRATION | AGENT | MIGRATION | MANUAL
    source_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    target_type: Mapped[str] = mapped_column(String(64))
    target_id: Mapped[uuid.UUID] = mapped_column()
    operation: Mapped[str] = mapped_column(String(32))
    actor_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[JsonDict] = mapped_column(default=dict)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)


class RetentionPolicy(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """Retention rule per entity class with legal hold (REQ-PLT-121)."""

    __tablename__ = "retention_policies"
    __table_args__ = (UniqueConstraint("tenant_id", "entity_type", name="uq_retention_policies_entity"),)

    entity_type: Mapped[str] = mapped_column(String(64))
    retention_days: Mapped[int] = mapped_column(default=3650)
    action: Mapped[str] = mapped_column(String(16), default="ARCHIVE")
    legal_hold: Mapped[bool] = mapped_column(default=False)
    classification: Mapped[str] = mapped_column(String(32), default="internal")
    is_active: Mapped[bool] = mapped_column(default=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ImportJob(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """Bulk import with validation, dry run and error report (REQ-PLT-117)."""

    __tablename__ = "import_jobs"
    __table_args__ = (Index("ix_import_jobs_tenant_status", "tenant_id", "status"),)

    entity_type: Mapped[str] = mapped_column(String(64))
    file_format: Mapped[str] = mapped_column(String(16), default="CSV")
    mode: Mapped[str] = mapped_column(String(16), default="DRY_RUN")
    status: Mapped[str] = mapped_column(String(16), default="PENDING")
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mapping: Mapped[JsonDict] = mapped_column(default=dict)
    total_rows: Mapped[int] = mapped_column(default=0)
    valid_rows: Mapped[int] = mapped_column(default=0)
    error_count: Mapped[int] = mapped_column(default=0)
    errors: Mapped[JsonList] = mapped_column(default=list)
    created_count: Mapped[int] = mapped_column(default=0)
    updated_count: Mapped[int] = mapped_column(default=0)
    idempotency_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    summary: Mapped[JsonDict] = mapped_column(default=dict)


def json_value(value: Any) -> JsonDict:  # pragma: no cover - helper for typed callers
    return value if isinstance(value, dict) else {"value": value}
