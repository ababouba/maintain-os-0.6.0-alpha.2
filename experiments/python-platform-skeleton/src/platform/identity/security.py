"""Password hashing and JWT helpers (REQ-SEC-002)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from cmms.config import get_settings
from cmms.platform.kernel.errors import UnauthorizedError
from cmms.platform.kernel.time import utcnow

__all__ = [
    "TokenType",
    "create_access_token",
    "create_refresh_token",
    "create_step_up_token",
    "decode_token",
    "generate_api_key",
    "hash_api_key",
    "hash_password",
    "verify_api_key",
    "verify_password",
]

_hasher = PasswordHasher(time_cost=2, memory_cost=32 * 1024, parallelism=2)
ISSUER = "agentic-cmms"
AUDIENCE = "agentic-cmms-api"


class TokenType:
    ACCESS = "access"
    REFRESH = "refresh"
    STEP_UP = "step_up"
    AGENT = "agent"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    if not password_hash:
        return False
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:  # pragma: no cover - corrupt hash
        return True


def generate_api_key() -> tuple[str, str, str]:
    """Return ``(full_key, prefix, sha256_hash)`` for a new API key."""
    prefix = secrets.token_hex(4)
    secret = secrets.token_urlsafe(32)
    full_key = f"cmmsk_{prefix}_{secret}"
    return full_key, prefix, hash_api_key(full_key)


def hash_api_key(full_key: str) -> str:
    return hashlib.sha256(full_key.encode("utf-8")).hexdigest()


def verify_api_key(full_key: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_api_key(full_key), expected_hash)


def _encode(claims: dict[str, Any], expires: timedelta) -> str:
    settings = get_settings()
    now = utcnow()
    payload = {
        **claims,
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + expires).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(
    *,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    roles: list[str],
    step_up: bool = False,
    extra: dict[str, Any] | None = None,
) -> str:
    settings = get_settings()
    claims: dict[str, Any] = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "roles": roles,
        "typ": TokenType.ACCESS,
        "amr": ["pwd", "otp"] if step_up else ["pwd"],
    }
    if extra:
        claims.update(extra)
    return _encode(claims, timedelta(minutes=settings.access_token_minutes))


def create_refresh_token(*, user_id: uuid.UUID, tenant_id: uuid.UUID) -> tuple[str, str]:
    """Return ``(token, jti)``."""
    settings = get_settings()
    jti = uuid.uuid4().hex
    token = _encode(
        {"sub": str(user_id), "tid": str(tenant_id), "typ": TokenType.REFRESH, "jti": jti},
        timedelta(days=settings.refresh_token_days),
    )
    return token, jti


def create_step_up_token(*, user_id: uuid.UUID, tenant_id: uuid.UUID) -> str:
    settings = get_settings()
    return _encode(
        {"sub": str(user_id), "tid": str(tenant_id), "typ": TokenType.STEP_UP},
        timedelta(minutes=settings.step_up_minutes),
    )


def create_agent_token(
    *,
    agent_id: str,
    tenant_id: uuid.UUID,
    scopes: list[str],
    on_behalf_of: uuid.UUID,
    delegation_id: uuid.UUID | None,
    ttl_seconds: int = 300,
) -> str:
    """Short-lived credential for one agent run (CON-013)."""
    return _encode(
        {
            "sub": agent_id,
            "tid": str(tenant_id),
            "typ": TokenType.AGENT,
            "scopes": scopes,
            "ob": str(on_behalf_of),
            "del": str(delegation_id) if delegation_id else None,
        },
        timedelta(seconds=ttl_seconds),
    )


def decode_token(token: str, *, expected_type: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid token.") from exc
    if expected_type is not None and claims.get("typ") != expected_type:
        raise UnauthorizedError("Unexpected token type.")
    return dict(claims)
