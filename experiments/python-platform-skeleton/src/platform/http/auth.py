"""Request authentication: bearer tokens, API keys, agent tokens, step-up.

Authentication runs once per request in the context middleware and the
resulting :class:`~cmms.platform.kernel.context.Principal` is cached on
``request.state``.  Authorization (RBAC/ABAC) happens in route dependencies.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import Request

from cmms.platform.identity import security
from cmms.platform.identity.service import authenticate_api_key, load_principal
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.db import session_scope
from cmms.platform.kernel.errors import UnauthorizedError

__all__ = ["PUBLIC_PATHS", "authenticate_request", "is_public_path"]

#: Paths that never require authentication (exact or prefix match).
PUBLIC_PATHS: tuple[str, ...] = (
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/auth/oidc",
    "/api/v1/health",
    "/api/v1/version",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/favicon.ico",
    "/assets/",
    "/static/",
)

AGENT_NAMESPACE = uuid.UUID("6f1d2c1e-7a52-4f0e-9a1a-2c9b0f5e7d31")


def is_public_path(path: str) -> bool:
    return any(path == prefix or path.startswith(prefix) for prefix in PUBLIC_PATHS)


def _agent_principal(claims: dict[str, Any]) -> ctx.Principal:
    agent_id = str(claims["sub"])
    return ctx.Principal(
        id=uuid.uuid5(AGENT_NAMESPACE, agent_id),
        kind="agent",
        tenant_id=uuid.UUID(claims["tid"]),
        roles=frozenset({"agent"}),
        permissions=frozenset(claims.get("scopes") or []),
        name=agent_id,
        agent_id=agent_id,
        attributes={"on_behalf_of": claims.get("ob"), "delegation_id": claims.get("del")},
    )


def authenticate_request(request: Request) -> tuple[ctx.Principal, dict[str, Any]]:
    """Resolve the principal for ``request`` or raise :class:`UnauthorizedError`."""
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise UnauthorizedError("A bearer token is required.")
    token = header[7:].strip()
    if token.startswith("cmmsk_"):
        with session_scope() as session:
            return authenticate_api_key(session, token), {}
    claims = security.decode_token(token)
    token_type = claims.get("typ")
    if token_type == security.TokenType.AGENT:
        principal = _agent_principal(claims)
        return principal, {
            "on_behalf_of": uuid.UUID(claims["ob"]) if claims.get("ob") else None,
            "delegation_id": uuid.UUID(claims["del"]) if claims.get("del") else None,
            "agent_id": principal.agent_id,
        }
    if token_type != security.TokenType.ACCESS:
        raise UnauthorizedError("An access token is required.")
    user_id = uuid.UUID(claims["sub"])
    tenant_id = uuid.UUID(claims["tid"])
    step_up = "otp" in (claims.get("amr") or [])
    step_up_header = request.headers.get("x-step-up-token")
    if step_up_header:
        step_claims = security.decode_token(step_up_header, expected_type=security.TokenType.STEP_UP)
        if step_claims.get("sub") != claims["sub"] or step_claims.get("tid") != claims["tid"]:
            raise UnauthorizedError("Step-up token does not match the session.")
        step_up = True
    with session_scope() as session:
        principal = load_principal(session, user_id, tenant_id, step_up=step_up)
    return principal, {}
