"""ETag / If-Match optimistic concurrency (REQ-PLT-013)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import Request

from cmms.platform.kernel.errors import PreconditionFailedError, ValidationError

__all__ = ["check_if_match", "etag_for", "etag_headers"]


def etag_for(instance: Any) -> str:
    """Strong ETag derived from the immutable id and the version counter."""
    identifier = getattr(instance, "id", None)
    version = getattr(instance, "version", None)
    if identifier is None:
        raise ValidationError("ETag requires an entity with an id.")
    return f'"{identifier}-{version if version is not None else 0}"'


def check_if_match(request: Request, instance: Any) -> None:
    """Enforce ``If-Match`` when the client supplied it."""
    header = request.headers.get("if-match")
    if not header or header.strip() == "*":
        return
    candidates = {token.strip() for token in header.split(",")}
    current = etag_for(instance)
    weak = current.replace("W/", "")
    if current not in candidates and weak not in candidates and f"W/{current}" not in candidates:
        raise PreconditionFailedError(
            f"The resource changed since it was loaded (current ETag {current}). Reload and retry."
        )


def etag_headers(instance: Any) -> dict[str, str]:
    return {"ETag": etag_for(instance)}


def parse_id(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise ValidationError(f"Invalid identifier: {value!r}") from exc
