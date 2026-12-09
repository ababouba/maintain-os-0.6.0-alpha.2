"""Identity service: login, refresh rotation, step-up, API keys, principals."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.identity import security
from cmms.platform.identity.models import ApiKey, RefreshToken, Role, User, UserRole, UserStatus
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from cmms.platform.kernel.time import utcnow
from cmms.platform.tenancy.models import Tenant, TenantStatus

__all__ = [
    "AuthenticatedSession",
    "authenticate_api_key",
    "authenticate_password",
    "issue_tokens",
    "load_principal",
    "revoke_refresh_token",
    "rotate_refresh_token",
    "step_up",
]

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    user: User
    tenant: Tenant
    roles: list[str]
    access_token: str
    refresh_token: str
    refresh_jti: str
    expires_in: int


def _tenant_by_slug(session: Session, slug: str | None) -> Tenant:
    if slug:
        tenant = session.execute(
            select(Tenant).where(Tenant.slug == slug).execution_options(skip_tenant_filter=True)
        ).scalar_one_or_none()
        if tenant is None:
            raise UnauthorizedError("Unknown tenant or credentials.")
        return tenant
    tenants = list(
        session.scalars(
            select(Tenant).where(Tenant.status == TenantStatus.ACTIVE).execution_options(skip_tenant_filter=True)
        )
    )
    if len(tenants) != 1:
        raise ValidationError("tenant_slug is required when more than one tenant exists.")
    return tenants[0]


def _roles_for(session: Session, user_id: uuid.UUID) -> tuple[list[str], frozenset[uuid.UUID]]:
    now = utcnow()
    rows = session.execute(
        select(Role.code, UserRole.site_ids)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(
            UserRole.user_id == user_id,
            Role.is_active.is_(True),
            (UserRole.valid_from.is_(None)) | (UserRole.valid_from <= now),
            (UserRole.valid_to.is_(None)) | (UserRole.valid_to > now),
        )
    ).all()
    roles: list[str] = []
    site_ids: set[uuid.UUID] = set()
    scoped = False
    for code, assignment_sites in rows:
        roles.append(code)
        for raw in assignment_sites or []:
            try:
                site_ids.add(uuid.UUID(str(raw)))
                scoped = True
            except ValueError:  # pragma: no cover - defensive
                continue
    return roles, (frozenset(site_ids) if scoped else frozenset())


def load_principal(
    session: Session, user_id: uuid.UUID, tenant_id: uuid.UUID, *, step_up: bool = False
) -> ctx.Principal:
    """Load a user principal with the permissions of its active roles."""
    user = session.get(User, user_id)
    if user is None or user.tenant_id != tenant_id:
        raise UnauthorizedError("Account not found in this tenant.")
    if user.status != UserStatus.ACTIVE:
        raise ForbiddenError(f"Account is {user.status.value.lower()}.")
    roles, role_sites = _roles_for(session, user_id)
    permissions: set[str] = set()
    from cmms.platform.authz.roles import ROLE_CATALOG

    for code in roles:
        definition = ROLE_CATALOG.get(code)
        if definition:
            permissions.update(definition.permissions)
    # Custom (tenant-defined) roles are stored in the database.
    custom = session.scalars(
        select(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, Role.is_active.is_(True))
    ).all()
    for role in custom:
        permissions.update(role.permissions or [])
    user_sites = frozenset(uuid.UUID(str(s)) for s in (user.site_ids or []) if _is_uuid(s))
    site_ids = user_sites or role_sites
    return ctx.Principal(
        id=user.id,
        kind="user",
        tenant_id=tenant_id,
        roles=frozenset(roles),
        permissions=frozenset(permissions),
        site_ids=site_ids,
        name=user.full_name,
        email=user.email,
        locale=user.locale,
        timezone=user.timezone,
        step_up=step_up,
    )


def _is_uuid(value: Any) -> bool:
    try:
        uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return False
    return True


def issue_tokens(session: Session, user: User, *, step_up: bool = False) -> AuthenticatedSession:
    from cmms.config import get_settings

    settings = get_settings()
    tenant = session.get(Tenant, user.tenant_id)
    if tenant is None:  # pragma: no cover - referential integrity
        raise UnauthorizedError("Tenant not found.")
    roles, _sites = _roles_for(session, user.id)
    access = security.create_access_token(user_id=user.id, tenant_id=user.tenant_id, roles=roles, step_up=step_up)
    refresh, jti = security.create_refresh_token(user_id=user.id, tenant_id=user.tenant_id)
    session.add(
        RefreshToken(
            tenant_id=user.tenant_id,
            user_id=user.id,
            jti=jti,
            expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
        )
    )
    user.last_login_at = utcnow()
    return AuthenticatedSession(
        user=user,
        tenant=tenant,
        roles=roles,
        access_token=access,
        refresh_token=refresh,
        refresh_jti=jti,
        expires_in=settings.access_token_minutes * 60,
    )


def authenticate_password(
    session: Session,
    *,
    email: str,
    password: str,
    tenant_slug: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthenticatedSession:
    """Verify credentials and issue tokens.  Constant-ish time on unknown users."""
    tenant = _tenant_by_slug(session, tenant_slug)
    with ctx.scoped_context(ctx.system_context(tenant.id, reason="auth")):
        user = session.execute(
            select(User).where(
                User.tenant_id == tenant.id,
                func.lower(User.email) == email.strip().lower(),
            )
        ).scalar_one_or_none()
        if user is None:
            # Hash a dummy password to keep timing comparable.
            security.verify_password(
                "$argon2id$v=19$m=32768,t=2,p=2$aaaaaaaaaaaaaaaa$aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", password
            )
            raise UnauthorizedError("Invalid email or password.")
        now = utcnow()
        if user.locked_until and user.locked_until > now:
            raise ForbiddenError("Account is temporarily locked. Try again later.")
        if user.status != UserStatus.ACTIVE:
            raise ForbiddenError(f"Account is {user.status.value.lower()}.")
        if not security.verify_password(user.password_hash, password):
            user.failed_login_count += 1
            if user.failed_login_count >= MAX_FAILED_LOGINS:
                user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
                user.status = UserStatus.LOCKED
            audit.record(
                session,
                action="auth.login_failed",
                entity_type="user",
                entity_id=user.id,
                after={"failed_login_count": user.failed_login_count, "locked": user.status == UserStatus.LOCKED},
                reason="invalid password",
            )
            session.commit()
            raise UnauthorizedError("Invalid email or password.")
        user.failed_login_count = 0
        user.locked_until = None
        if user.password_hash and security.needs_rehash(user.password_hash):
            user.password_hash = security.hash_password(password)
        result = issue_tokens(session, user)
        audit.record(
            session,
            action="auth.login",
            entity_type="user",
            entity_id=user.id,
            after={"ip": ip_address, "ua": user_agent},
        )
        return result


def _refresh_row(session: Session, token: str) -> tuple[RefreshToken, dict[str, Any]]:
    claims = security.decode_token(token, expected_type=security.TokenType.REFRESH)
    tenant_id = uuid.UUID(claims["tid"])
    user_id = uuid.UUID(claims["sub"])
    with ctx.scoped_context(ctx.system_context(tenant_id, reason="auth")):
        row = session.execute(
            select(RefreshToken).where(
                RefreshToken.tenant_id == tenant_id,
                RefreshToken.user_id == user_id,
                RefreshToken.jti == claims["jti"],
            )
        ).scalar_one_or_none()
    if row is None:
        raise UnauthorizedError("Refresh token is not recognized.")
    return row, claims


def rotate_refresh_token(session: Session, token: str) -> AuthenticatedSession:
    """Rotate a refresh token; reuse of a revoked token revokes the account's tokens."""
    row, claims = _refresh_row(session, token)
    tenant_id = uuid.UUID(claims["tid"])
    user_id = uuid.UUID(claims["sub"])
    with ctx.scoped_context(ctx.system_context(tenant_id, reason="auth")):
        now = utcnow()
        if row.revoked_at is not None:
            # Reuse detection: revoke every active token for the user.
            for other in session.scalars(
                select(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            ):
                other.revoked_at = now
            audit.record(
                session,
                action="auth.refresh_reuse_detected",
                entity_type="user",
                entity_id=user_id,
                reason="revoked token replayed",
            )
            session.commit()
            raise UnauthorizedError("Refresh token has been revoked.")
        if row.expires_at <= now:
            raise UnauthorizedError("Refresh token has expired.")
        user = session.get(User, user_id)
        if user is None or user.status != UserStatus.ACTIVE:
            raise ForbiddenError("Account is not active.")
        result = issue_tokens(session, user)
        row.revoked_at = now
        row.replaced_by = result.refresh_jti
        audit.record(session, action="auth.refresh", entity_type="user", entity_id=user_id)
        return result


def revoke_refresh_token(session: Session, token: str) -> None:
    row, claims = _refresh_row(session, token)
    tenant_id = uuid.UUID(claims["tid"])
    with ctx.scoped_context(ctx.system_context(tenant_id, reason="auth")):
        row.revoked_at = utcnow()
        audit.record(session, action="auth.logout", entity_type="user", entity_id=row.user_id)


def revoke_all_tokens(session: Session, user_id: uuid.UUID) -> int:
    rows = list(
        session.scalars(select(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None)))
    )
    now = utcnow()
    for row in rows:
        row.revoked_at = now
    return len(rows)


def step_up(session: Session, *, user_id: uuid.UUID, password: str) -> str:
    """Re-verify the password and return a short-lived step-up token."""
    user = session.get(User, user_id)
    if user is None:
        raise NotFoundError("user", user_id)
    if not security.verify_password(user.password_hash, password):
        audit.record(session, action="auth.step_up_failed", entity_type="user", entity_id=user_id)
        raise UnauthorizedError("Password confirmation failed.")
    audit.record(session, action="auth.step_up", entity_type="user", entity_id=user_id)
    return security.create_step_up_token(user_id=user.id, tenant_id=user.tenant_id)


def create_api_key(
    session: Session,
    *,
    name: str,
    scopes: list[str],
    rate_limit_per_minute: int = 120,
    expires_in_days: int | None = None,
    description: str | None = None,
) -> tuple[str, ApiKey]:
    """Create an API key; the plaintext key is returned once and never stored."""
    full_key, prefix, key_hash = security.generate_api_key()
    row = ApiKey(
        name=name,
        prefix=prefix,
        key_hash=key_hash,
        scopes=scopes,
        rate_limit_per_minute=rate_limit_per_minute,
        expires_at=utcnow() + timedelta(days=expires_in_days) if expires_in_days else None,
        description=description,
        created_by=ctx.current_principal().id if ctx.current_context().principal else None,
    )
    session.add(row)
    audit.record(
        session,
        action="platform.apikey.created",
        entity_type="api_key",
        entity_id=row.id,
        after={"name": name, "scopes": scopes},
    )
    return full_key, row


def authenticate_api_key(session: Session, full_key: str) -> ctx.Principal:
    parts = full_key.split("_")
    if len(parts) != 3 or parts[0] != "cmmsk":
        raise UnauthorizedError("Invalid API key.")
    prefix = parts[1]
    candidates = list(
        session.scalars(select(ApiKey).where(ApiKey.prefix == prefix).execution_options(skip_tenant_filter=True))
    )
    for row in candidates:
        if not security.verify_api_key(full_key, row.key_hash):
            continue
        if row.revoked_at is not None:
            raise UnauthorizedError("API key has been revoked.")
        if row.expires_at is not None and row.expires_at <= utcnow():
            raise UnauthorizedError("API key has expired.")
        row.last_used_at = utcnow()
        with ctx.scoped_context(ctx.system_context(row.tenant_id, reason="api_key")):
            audit.record(session, action="auth.api_key_used", entity_type="api_key", entity_id=row.id)
        return ctx.Principal(
            id=row.id,
            kind="api_key",
            tenant_id=row.tenant_id,
            roles=frozenset({"api_key"}),
            permissions=frozenset(row.scopes or []),
            name=row.name,
            attributes={"rate_limit_per_minute": row.rate_limit_per_minute},
        )
    raise UnauthorizedError("Invalid API key.")


def ensure_email_available(session: Session, tenant_id: uuid.UUID, email: str) -> None:
    existing = session.execute(
        select(User.id).where(User.tenant_id == tenant_id, func.lower(User.email) == email.strip().lower())
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("A user with this email already exists in the tenant.")
