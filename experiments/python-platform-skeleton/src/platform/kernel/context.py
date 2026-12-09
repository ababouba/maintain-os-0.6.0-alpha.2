"""Request / job / agent-run context.

One immutable :class:`RequestContext` travels with every unit of work through a
``contextvars`` variable.  It carries the tenant, the acting principal, the
trace id and the attribution chain (on-behalf-of, delegation, agent) that
CON-020 requires on every mutation.  The same context is used by HTTP
requests, background jobs and agent runs (TASK-S0-005).
"""

from __future__ import annotations

import contextvars
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from fnmatch import fnmatchcase
from typing import Any

from cmms.platform.kernel.errors import ForbiddenError, UnauthorizedError

__all__ = [
    "Principal",
    "RequestContext",
    "current_context",
    "current_principal",
    "current_tenant_id",
    "require_tenant_id",
    "system_context",
    "use_context",
]


@dataclass(frozen=True, slots=True)
class Principal:
    """The authenticated actor: a user, an agent, an API key or the system."""

    id: uuid.UUID
    kind: str  # "user" | "agent" | "api_key" | "system"
    tenant_id: uuid.UUID | None
    roles: frozenset[str] = frozenset()
    permissions: frozenset[str] = frozenset()
    site_ids: frozenset[uuid.UUID] = frozenset()
    name: str = ""
    email: str = ""
    locale: str = "en"
    timezone: str = "UTC"
    agent_id: str | None = None
    step_up: bool = False
    attributes: dict[str, Any] = field(default_factory=dict)

    def has_permission(self, permission: str) -> bool:
        """Check a permission against the granted patterns (``*`` wildcard)."""
        return any(fnmatchcase(permission, pattern) for pattern in self.permissions)


@dataclass(frozen=True, slots=True)
class RequestContext:
    """Everything a unit of work needs to be attributable."""

    trace_id: str
    tenant_id: uuid.UUID | None = None
    principal: Principal | None = None
    locale: str = "en"
    on_behalf_of: uuid.UUID | None = None
    delegation_id: uuid.UUID | None = None
    agent_id: str | None = None
    agent_version: str | None = None
    reason: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    source: str = "api"  # "api" | "job" | "agent" | "seed" | "test"

    def with_reason(self, reason: str | None) -> RequestContext:
        return replace(self, reason=reason)

    def attribution(self) -> dict[str, Any]:
        """Attribution fields recorded on every audit entry (CON-020)."""
        return {
            "actor_type": self.principal.kind if self.principal else "system",
            "actor_id": str(self.principal.id) if self.principal else None,
            "actor_name": self.principal.name if self.principal else "system",
            "on_behalf_of": str(self.on_behalf_of) if self.on_behalf_of else None,
            "delegation_id": str(self.delegation_id) if self.delegation_id else None,
            "agent_id": self.agent_id or (self.principal.agent_id if self.principal else None),
            "agent_version": self.agent_version,
            "trace_id": self.trace_id,
            "reason": self.reason,
            "source": self.source,
        }


_empty = RequestContext(trace_id="")
_var: contextvars.ContextVar[RequestContext] = contextvars.ContextVar("cmms_request_context", default=_empty)


def current_context() -> RequestContext:
    """Return the active context (an empty, tenant-less context if unset)."""
    return _var.get()


def use_context(ctx: RequestContext) -> contextvars.Token[RequestContext]:
    """Activate ``ctx`` and return the token needed to restore the previous one."""
    return _var.set(ctx)


def reset_context(token: contextvars.Token[RequestContext]) -> None:
    _var.reset(token)


@contextmanager
def scoped_context(ctx: RequestContext) -> Iterator[RequestContext]:
    """Temporarily activate ``ctx`` (used by jobs and agent runs)."""
    token = _var.set(ctx)
    try:
        yield ctx
    finally:
        _var.reset(token)


def current_tenant_id() -> uuid.UUID | None:
    return _var.get().tenant_id


def require_tenant_id() -> uuid.UUID:
    tenant_id = _var.get().tenant_id
    if tenant_id is None:
        raise ForbiddenError("No tenant context is active for this operation.")
    return tenant_id


def current_principal() -> Principal:
    principal = _var.get().principal
    if principal is None:
        raise UnauthorizedError()
    return principal


def system_context(
    tenant_id: uuid.UUID | None = None, *, trace_id: str | None = None, reason: str = "system"
) -> RequestContext:
    """Build a system context for seeds, migrations and maintenance jobs."""
    return RequestContext(
        trace_id=trace_id or uuid.uuid4().hex,
        tenant_id=tenant_id,
        principal=Principal(
            id=uuid.UUID(int=0),
            kind="system",
            tenant_id=tenant_id,
            roles=frozenset({"system"}),
            permissions=frozenset({"*"}),
            name="system",
        ),
        reason=reason,
        source="job",
    )
