"""FastAPI dependencies and the permission-aware route class.

Every route declares its required permissions with :func:`requires`.  The
:class:`PermissionRoute` turns the declaration into (1) a request-time check
and (2) an ``x-permissions`` OpenAPI extension, which ``tools/check_permissions``
verifies in CI (REQ-SEC-001).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Generator, Sequence
from typing import Any, TypeVar

from fastapi import Depends, Request
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from cmms.platform.authz import policy
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.db import get_session_factory
from cmms.platform.kernel.errors import ForbiddenError, UnauthorizedError

__all__ = [
    "PermissionRoute",
    "get_db",
    "get_principal",
    "get_request_context",
    "permission_dependency",
    "require",
    "require_any",
    "requires",
]

F = TypeVar("F", bound=Callable[..., Any])

_PERMISSION_ATTR = "__cmms_permissions__"


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped session; commit on success, rollback on error."""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_request_context(request: Request) -> ctx.RequestContext:
    return getattr(request.state, "context", None) or ctx.current_context()


def get_principal(request: Request) -> ctx.Principal:
    principal = getattr(request.state, "principal", None)
    if principal is None:
        raise UnauthorizedError()
    return principal


def requires(*permissions: str, any_of: bool = False) -> Callable[[F], F]:
    """Declare the permissions a route requires (all of them by default)."""

    def decorator(func: F) -> F:
        setattr(func, _PERMISSION_ATTR, (tuple(permissions), any_of))
        return func

    return decorator


def permission_dependency(permissions: Sequence[str], any_of: bool = False) -> Callable[..., ctx.Principal]:
    """Build a dependency that enforces ``permissions`` for the principal."""

    def dependency(principal: ctx.Principal = Depends(get_principal)) -> ctx.Principal:
        if not permissions:
            return principal
        if any_of:
            for permission in permissions:
                if policy.check(principal, permission).allowed:
                    return principal
            raise ForbiddenError(f"Requires one of: {', '.join(permissions)}.")
        for permission in permissions:
            policy.check(principal, permission).raise_for_status()
        return principal

    return dependency


def require(*permissions: str) -> Callable[..., ctx.Principal]:
    """Dependency: require every listed permission."""
    return permission_dependency(permissions, any_of=False)


def require_any(*permissions: str) -> Callable[..., ctx.Principal]:
    """Dependency: require at least one of the listed permissions."""
    return permission_dependency(permissions, any_of=True)


class PermissionRoute(APIRoute):
    """``APIRoute`` that enforces and documents declared permissions."""

    def __init__(self, path: str, endpoint: Callable[..., Any], **kwargs: Any) -> None:
        meta = getattr(endpoint, _PERMISSION_ATTR, None)
        if meta is not None:
            permissions, any_of = meta
            dependencies = list(kwargs.get("dependencies") or [])
            dependencies.append(Depends(permission_dependency(permissions, any_of)))
            kwargs["dependencies"] = dependencies
            extra = dict(kwargs.get("openapi_extra") or {})
            extra["x-permissions"] = list(permissions)
            if any_of:
                extra["x-permissions-mode"] = "any"
            kwargs["openapi_extra"] = extra
        super().__init__(path, endpoint, **kwargs)


def parse_uuid(value: str | uuid.UUID) -> uuid.UUID:
    """Parse a path parameter id, raising a validation error on bad input."""
    from cmms.platform.kernel.errors import ValidationError

    try:
        return uuid.UUID(str(value))
    except ValueError as exc:
        raise ValidationError(f"Invalid identifier: {value!r}") from exc
