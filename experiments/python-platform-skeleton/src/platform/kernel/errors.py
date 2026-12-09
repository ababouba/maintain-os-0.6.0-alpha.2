"""Error taxonomy and RFC 9457 problem details (REQ-PLT-014).

Every failure that reaches a client is an :class:`AppError` with a stable
machine-readable ``code``.  The HTTP layer renders it as
``application/problem+json``; the tool gateway renders it as a structured tool
error.  Codes are part of the public contract: never rename, only add.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

__all__ = [
    "AppError",
    "ConflictError",
    "ErrorCode",
    "ForbiddenError",
    "IdempotencyConflictError",
    "InvalidTransitionError",
    "NotFoundError",
    "PolicyDeniedError",
    "PreconditionFailedError",
    "RateLimitedError",
    "UnauthorizedError",
    "ValidationError",
]


class ErrorCode(StrEnum):
    """Stable machine-readable error codes."""

    VALIDATION = "validation_error"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    DUPLICATE = "duplicate"
    FORBIDDEN = "forbidden"
    UNAUTHORIZED = "unauthorized"
    PRECONDITION_FAILED = "precondition_failed"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    IDEMPOTENCY_KEY_REQUIRED = "idempotency_key_required"
    INVALID_TRANSITION = "invalid_transition"
    GUARD_FAILED = "guard_failed"
    POLICY_DENIED = "policy_denied"
    APPROVAL_REQUIRED = "approval_required"
    RATE_LIMITED = "rate_limited"
    TENANT_MISMATCH = "tenant_mismatch"
    READ_ONLY_OT = "read_only_ot"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    BUDGET_EXCEEDED = "budget_exceeded"
    KILL_SWITCH = "kill_switch_active"
    INTERNAL = "internal_error"


_PROBLEM_BASE = "https://agentic-cmms.dev/problems/"


class AppError(Exception):
    """Base class for all application errors."""

    code: ErrorCode = ErrorCode.INTERNAL
    status: int = 500
    title: str = "Internal error"

    def __init__(
        self,
        detail: str | None = None,
        *,
        code: ErrorCode | None = None,
        status: int | None = None,
        title: str | None = None,
        errors: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
        context: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail or title or self.title)
        self.detail = detail or title or self.title
        if code is not None:
            self.code = code
        if status is not None:
            self.status = status
        if title is not None:
            self.title = title
        self.errors = errors or []
        self.headers = headers or {}
        self.context = context or {}

    def problem(self, *, instance: str | None = None, trace_id: str | None = None) -> dict[str, Any]:
        """Return the RFC 9457 problem details body."""
        body: dict[str, Any] = {
            "type": f"{_PROBLEM_BASE}{self.code.value}",
            "title": self.title,
            "status": self.status,
            "code": self.code.value,
            "detail": self.detail,
        }
        if instance:
            body["instance"] = instance
        if trace_id:
            body["trace_id"] = trace_id
        if self.errors:
            body["errors"] = self.errors
        if self.context:
            body["context"] = self.context
        return body

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"{type(self).__name__}(code={self.code.value!r}, status={self.status}, detail={self.detail!r})"


class ValidationError(AppError):
    code = ErrorCode.VALIDATION
    status = 422
    title = "Validation failed"

    def __init__(self, detail: str = "The request payload is invalid.", **kwargs: Any) -> None:
        super().__init__(detail, **kwargs)


class NotFoundError(AppError):
    code = ErrorCode.NOT_FOUND
    status = 404
    title = "Resource not found"

    def __init__(self, resource: str, identifier: object = None, **kwargs: Any) -> None:
        detail = f"{resource} not found" if identifier is None else f"{resource} {identifier} not found"
        super().__init__(detail, **kwargs)
        self.resource = resource
        self.identifier = identifier


class ConflictError(AppError):
    code = ErrorCode.CONFLICT
    status = 409
    title = "Conflict"


class ForbiddenError(AppError):
    code = ErrorCode.FORBIDDEN
    status = 403
    title = "Forbidden"

    def __init__(self, detail: str = "You do not have permission to perform this action.", **kwargs: Any) -> None:
        super().__init__(detail, **kwargs)


class UnauthorizedError(AppError):
    code = ErrorCode.UNAUTHORIZED
    status = 401
    title = "Unauthorized"

    def __init__(self, detail: str = "Authentication is required.", **kwargs: Any) -> None:
        headers = {"WWW-Authenticate": "Bearer"}
        headers.update(kwargs.pop("headers", {}) or {})
        super().__init__(detail, headers=headers, **kwargs)


class PreconditionFailedError(AppError):
    code = ErrorCode.PRECONDITION_FAILED
    status = 412
    title = "Precondition failed"

    def __init__(self, detail: str = "The resource was modified by someone else.", **kwargs: Any) -> None:
        super().__init__(detail, **kwargs)


class IdempotencyConflictError(AppError):
    code = ErrorCode.IDEMPOTENCY_CONFLICT
    status = 409
    title = "Idempotency key reused with a different request"


class InvalidTransitionError(AppError):
    code = ErrorCode.INVALID_TRANSITION
    status = 409
    title = "Invalid state transition"

    def __init__(self, machine: str, state: str, transition: str, **kwargs: Any) -> None:
        detail = f"{machine}: cannot apply transition '{transition}' from state '{state}'"
        super().__init__(detail, **kwargs)
        self.machine = machine
        self.state = state
        self.transition = transition


class PolicyDeniedError(AppError):
    code = ErrorCode.POLICY_DENIED
    status = 403
    title = "Denied by policy"

    def __init__(self, detail: str = "The policy engine denied this action.", **kwargs: Any) -> None:
        super().__init__(detail, **kwargs)


class RateLimitedError(AppError):
    code = ErrorCode.RATE_LIMITED
    status = 429
    title = "Too many requests"

    def __init__(self, detail: str = "Rate limit exceeded.", *, retry_after: int = 60, **kwargs: Any) -> None:
        headers = {"Retry-After": str(retry_after)}
        headers.update(kwargs.pop("headers", {}) or {})
        super().__init__(detail, headers=headers, **kwargs)
        self.retry_after = retry_after
