"""Identity HTTP API: login, tokens, step-up, profile, API keys."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.authz.roles import ROLE_CATALOG
from cmms.platform.http.deps import PermissionRoute, get_db, get_principal, requires
from cmms.platform.identity import service
from cmms.platform.identity.models import ApiKey, Role, User, UserRole, UserStatus
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ConflictError, NotFoundError, ValidationError
from cmms.platform.kernel.schemas import FieldOverride, SchemaSpec, make_schemas
from cmms.platform.kernel.time import utcnow

router = APIRouter(prefix="/auth", tags=["auth"], route_class=PermissionRoute)
admin_router = APIRouter(prefix="/platform", tags=["platform:identity"], route_class=PermissionRoute)


class LoginRequest(BaseModel):
    email: str
    password: str
    tenant_slug: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class StepUpRequest(BaseModel):
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth token type, not a secret
    expires_in: int
    user: dict[str, Any]
    tenant: dict[str, Any]
    roles: list[str]


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    tenant_id: uuid.UUID
    roles: list[str]
    permissions: list[str]
    locale: str
    timezone: str
    site_ids: list[uuid.UUID]
    step_up: bool


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    scopes: list[str] = Field(default_factory=list)
    rate_limit_per_minute: int = Field(default=120, ge=1, le=100_000)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)
    description: str | None = None


class ApiKeyRead(BaseModel):
    id: uuid.UUID
    name: str
    prefix: str
    scopes: list[str]
    rate_limit_per_minute: int
    expires_at: Any
    last_used_at: Any
    revoked_at: Any
    description: str | None

    model_config = {"from_attributes": True}


def _user_dict(user: User) -> dict[str, Any]:
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "locale": user.locale,
        "timezone": user.timezone,
        "site_ids": [str(s) for s in (user.site_ids or [])],
        "status": user.status.value,
    }


@router.post("/login", response_model=TokenResponse, summary="Password login")
def login(payload: LoginRequest, request: Request, session: Session = Depends(get_db)) -> TokenResponse:
    result = service.authenticate_password(
        session,
        email=payload.email,
        password=payload.password,
        tenant_slug=payload.tenant_slug,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return TokenResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        expires_in=result.expires_in,
        user=_user_dict(result.user),
        tenant={"id": str(result.tenant.id), "slug": result.tenant.slug, "name": result.tenant.name},
        roles=result.roles,
    )


@router.post("/refresh", response_model=TokenResponse, summary="Rotate the refresh token")
def refresh(payload: RefreshRequest, session: Session = Depends(get_db)) -> TokenResponse:
    result = service.rotate_refresh_token(session, payload.refresh_token)
    return TokenResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        expires_in=result.expires_in,
        user=_user_dict(result.user),
        tenant={"id": str(result.tenant.id), "slug": result.tenant.slug, "name": result.tenant.name},
        roles=result.roles,
    )


@router.post("/logout", status_code=204, summary="Revoke the refresh token")
@requires("platform.session.revoke")
def logout(payload: RefreshRequest, session: Session = Depends(get_db)) -> None:
    service.revoke_refresh_token(session, payload.refresh_token)


@router.post("/step-up", summary="Confirm the password and obtain a step-up token")
@requires("platform.session.revoke")
def step_up(
    payload: StepUpRequest,
    principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    if principal.tenant_id is None:
        raise ValidationError("Step-up requires a tenant context.")
    token = service.step_up(session, user_id=principal.id, password=payload.password)
    return {"step_up_token": token, "expires_in": 600}


@router.get("/me", response_model=MeResponse, summary="Current principal")
def me(principal: ctx.Principal = Depends(get_principal)) -> MeResponse:
    return MeResponse(
        id=principal.id,
        email=principal.email,
        full_name=principal.name,
        tenant_id=principal.tenant_id or uuid.UUID(int=0),
        roles=sorted(principal.roles),
        permissions=sorted(principal.permissions),
        locale=principal.locale,
        timezone=principal.timezone,
        site_ids=sorted(principal.site_ids, key=str),
        step_up=principal.step_up,
    )


@router.get("/roles", summary="System role catalog")
def role_catalog() -> list[dict[str, Any]]:
    return [
        {
            "code": definition.code,
            "name": definition.name,
            "description": definition.description,
            "permissions": list(definition.permissions),
        }
        for definition in ROLE_CATALOG.values()
    ]


# ---------------------------------------------------------------------------
# Users and roles (administrative)
# ---------------------------------------------------------------------------
role_schemas = make_schemas(
    SchemaSpec(
        model=Role,
        name="Role",
        fields={"permissions": FieldOverride(type=list[str])},
    )
)


class UserCreate(BaseModel):
    email: str
    full_name: str
    password: str | None = None
    status: UserStatus = UserStatus.ACTIVE
    job_title: str | None = None
    craft: str | None = None
    locale: str = "en"
    timezone: str = "UTC"
    site_ids: list[uuid.UUID] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list, description="Role codes to assign.")


class UserRead(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    status: UserStatus
    job_title: str | None
    craft: str | None
    locale: str
    timezone: str
    site_ids: list[uuid.UUID]
    roles: list[str]
    last_login_at: Any
    created_at: Any

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    full_name: str | None = None
    status: UserStatus | None = None
    job_title: str | None = None
    craft: str | None = None
    locale: str | None = None
    timezone: str | None = None
    site_ids: list[uuid.UUID] | None = None
    roles: list[str] | None = None
    password: str | None = None


def _user_read(session: Session, user: User, roles: list[str] | None = None) -> UserRead:
    return UserRead(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        status=user.status,
        job_title=user.job_title,
        craft=user.craft,
        locale=user.locale,
        timezone=user.timezone,
        site_ids=[uuid.UUID(str(s)) for s in (user.site_ids or [])],
        roles=roles if roles is not None else _roles_of(session, user.id),
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def _roles_of(session: Session, user_id: uuid.UUID) -> list[str]:
    return list(
        session.scalars(
            select(Role.code).join(UserRole, UserRole.role_id == Role.id).where(UserRole.user_id == user_id)
        )
    )


def _assign_roles(session: Session, user: User, role_codes: list[str]) -> None:
    wanted = set(role_codes)
    existing = dict(
        session.execute(
            select(Role.code, UserRole).join(UserRole, UserRole.role_id == Role.id).where(UserRole.user_id == user.id)
        ).all()
    )
    for code in wanted - set(existing):
        role = session.execute(select(Role).where(Role.code == code)).scalar_one_or_none()
        if role is None:
            raise NotFoundError("role", code)
        session.add(UserRole(tenant_id=user.tenant_id, user_id=user.id, role_id=role.id))
    for code in set(existing) - wanted:
        session.delete(existing[code])


@admin_router.get("/users", response_model=list[UserRead], summary="List users")
@requires("platform.user.read")
def list_users(
    q: str | None = None,
    limit: int = 100,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[UserRead]:
    stmt = select(User).order_by(User.full_name).limit(min(limit, 500))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(User.email.ilike(pattern) | User.full_name.ilike(pattern))
    return [_user_read(session, user) for user in session.scalars(stmt)]


@admin_router.post("/users", response_model=UserRead, status_code=201, summary="Create a user")
@requires("platform.user.create")
def create_user(
    payload: UserCreate,
    principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> UserRead:
    from cmms.platform.identity.security import hash_password

    if principal.tenant_id is None:
        raise ValidationError("A tenant context is required.")
    service.ensure_email_available(session, principal.tenant_id, payload.email)
    user = User(
        email=payload.email.strip().lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password) if payload.password else None,
        status=payload.status,
        job_title=payload.job_title,
        craft=payload.craft,
        locale=payload.locale,
        timezone=payload.timezone,
        site_ids=[str(s) for s in payload.site_ids],
        password_changed_at=utcnow() if payload.password else None,
        created_by=principal.id,
    )
    session.add(user)
    session.flush()
    _assign_roles(session, user, payload.roles)
    audit.record(
        session,
        action="platform.user.created",
        entity_type="user",
        entity_id=user.id,
        after={"email": user.email, "roles": payload.roles},
    )
    return _user_read(session, user, payload.roles)


@admin_router.patch("/users/{user_id}", response_model=UserRead, summary="Update a user")
@requires("platform.user.update")
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    reason: str | None = None,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> UserRead:
    from cmms.platform.identity.security import hash_password

    user = session.get(User, user_id)
    if user is None:
        raise NotFoundError("user", user_id)
    before = {"status": user.status.value, "roles": _roles_of(session, user.id), "site_ids": user.site_ids}
    changes = payload.model_dump(exclude_unset=True)
    if "password" in changes:
        password = changes.pop("password")
        if password:
            user.password_hash = hash_password(password)
            user.password_changed_at = utcnow()
    roles = changes.pop("roles", None)
    for key, value in changes.items():
        if key == "site_ids" and value is not None:
            value = [str(s) for s in value]
        setattr(user, key, value)
    if roles is not None:
        _assign_roles(session, user, roles)
    session.flush()
    audit.record(
        session,
        action="platform.user.updated",
        entity_type="user",
        entity_id=user.id,
        before=before,
        after={"status": user.status.value, "roles": _roles_of(session, user.id), "site_ids": user.site_ids},
        reason=reason,
    )
    return _user_read(session, user)


@admin_router.get("/roles", response_model=list[role_schemas.read], summary="List roles")
@requires("platform.role.read")
def list_roles(
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[Any]:
    return list(session.scalars(select(Role).order_by(Role.code)))


@admin_router.post("/roles", response_model=role_schemas.read, status_code=201, summary="Create a custom role")
@requires("platform.role.create")
def create_role(
    payload: role_schemas.create,  # type: ignore[name-defined]
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Any:
    if any(pattern == "*" for pattern in payload.permissions):
        raise ValidationError("Only the platform administrator role may hold the '*' permission.")
    if session.execute(select(Role.id).where(Role.code == payload.code)).scalar_one_or_none():
        raise ConflictError("A role with this code already exists.")
    role = Role(**payload.model_dump(exclude_unset=True), is_system=False)
    session.add(role)
    session.flush()
    audit.record(
        session,
        action="platform.role.created",
        entity_type="role",
        entity_id=role.id,
        after={"code": role.code, "permissions": role.permissions},
    )
    return role


@admin_router.patch("/roles/{role_id}", response_model=role_schemas.read, summary="Update a custom role")
@requires("platform.role.update")
def update_role(
    role_id: uuid.UUID,
    payload: role_schemas.update,  # type: ignore[name-defined]
    reason: str | None = None,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Any:
    role = session.get(Role, role_id)
    if role is None:
        raise NotFoundError("role", role_id)
    if role.is_system:
        raise ConflictError("System roles cannot be modified; create a custom role instead.")
    before = {"permissions": role.permissions, "is_active": role.is_active}
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key == "permissions" and value is not None and any(pattern == "*" for pattern in value):
            raise ValidationError("Only the platform administrator role may hold the '*' permission.")
        setattr(role, key, value)
    session.flush()
    audit.record(
        session,
        action="platform.role.updated",
        entity_type="role",
        entity_id=role.id,
        before=before,
        after={"permissions": role.permissions, "is_active": role.is_active},
        reason=reason,
    )
    return role


# ---------------------------------------------------------------------------
# API keys
# ---------------------------------------------------------------------------
@admin_router.get("/api-keys", response_model=list[ApiKeyRead], summary="List API keys")
@requires("platform.apikey.read")
def list_api_keys(
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[ApiKey]:
    return list(session.scalars(select(ApiKey).order_by(ApiKey.created_at.desc())))


@admin_router.post("/api-keys", status_code=201, summary="Create an API key (shown once)")
@requires("platform.apikey.create")
def create_api_key(
    payload: ApiKeyCreate,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    if any(pattern == "*" for pattern in payload.scopes):
        raise ValidationError("API keys may not hold the '*' scope.")
    full_key, row = service.create_api_key(
        session,
        name=payload.name,
        scopes=payload.scopes,
        rate_limit_per_minute=payload.rate_limit_per_minute,
        expires_in_days=payload.expires_in_days,
        description=payload.description,
    )
    return {"api_key": full_key, "key": ApiKeyRead.model_validate(row).model_dump(mode="json")}


@admin_router.delete("/api-keys/{key_id}", status_code=204, summary="Revoke an API key")
@requires("platform.apikey.revoke")
def revoke_api_key(
    key_id: uuid.UUID,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> None:
    row = session.get(ApiKey, key_id)
    if row is None:
        raise NotFoundError("api_key", key_id)
    row.revoked_at = utcnow()
    audit.record(session, action="platform.apikey.revoked", entity_type="api_key", entity_id=row.id)


__all__ = ["admin_router", "router"]
