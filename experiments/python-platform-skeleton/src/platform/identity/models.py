"""Identity models (REQ-PLT-101, REQ-SEC-002).

Users are tenant-scoped.  Roles are bundles of permission patterns; a role
assignment can be limited to a set of sites (ABAC site scope).  Agent
identities live in the ``agents`` module and are principals of kind
``agent`` — they are never rows in ``users``.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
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

__all__ = ["ApiKey", "OidcIdentity", "RefreshToken", "Role", "User", "UserRole", "UserStatus"]


class UserStatus(enum.StrEnum):
    INVITED = "INVITED"
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"
    LOCKED = "LOCKED"


class User(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """A human account."""

    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),)

    email: Mapped[str] = mapped_column(String(320), index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[UserStatus] = mapped_column(enum_col(UserStatus), default=UserStatus.INVITED, nullable=False)
    job_title: Mapped[str | None] = mapped_column(String(128), nullable=True)
    craft: Mapped[str | None] = mapped_column(String(64), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    locale: Mapped[str] = mapped_column(String(16), default="en")
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    site_ids: Mapped[JsonList] = mapped_column(default=list)  # empty = all sites
    manager_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    preferences: Mapped[JsonDict] = mapped_column(default=dict)
    mfa_enabled: Mapped[bool] = mapped_column(default=False)
    failed_login_count: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    password_changed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    out_of_office_until: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    delegate_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class Role(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin, VersionMixin):
    """A named bundle of permission patterns."""

    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_roles_tenant_code"),)

    code: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    permissions: Mapped[JsonList] = mapped_column(default=list)
    is_system: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)


class UserRole(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """Assignment of a role to a user, optionally limited to sites."""

    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("tenant_id", "user_id", "role_id", name="uq_user_roles_tenant_user_role"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), index=True)
    site_ids: Mapped[JsonList] = mapped_column(default=list)
    valid_from: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    valid_to: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class RefreshToken(Base, IdMixin, TenantMixin, TimestampMixin):
    """One refresh-token family member (rotation + revocation, REQ-SEC-002)."""

    __tablename__ = "refresh_tokens"
    __table_args__ = (Index("ix_refresh_tokens_tenant_jti", "tenant_id", "jti", unique=True),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    jti: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    replaced_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)


class ApiKey(Base, IdMixin, TenantMixin, TimestampMixin, ActorMixin):
    """Machine credential with scopes and its own rate limit (REQ-PLT-115)."""

    __tablename__ = "api_keys"
    __table_args__ = (UniqueConstraint("tenant_id", "prefix", name="uq_api_keys_tenant_prefix"),)

    name: Mapped[str] = mapped_column(String(128))
    prefix: Mapped[str] = mapped_column(String(16), index=True)
    key_hash: Mapped[str] = mapped_column(String(255))
    scopes: Mapped[JsonList] = mapped_column(default=list)  # permission patterns
    rate_limit_per_minute: Mapped[int] = mapped_column(default=120)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class OidcIdentity(Base, IdMixin, TenantMixin, TimestampMixin):
    """Link between an external OIDC subject and a local user."""

    __tablename__ = "oidc_identities"
    __table_args__ = (UniqueConstraint("tenant_id", "issuer", "subject", name="uq_oidc_identities_issuer_subject"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    issuer: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
