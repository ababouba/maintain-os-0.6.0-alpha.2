"""Idempotency-Key middleware with request hashing and response replay.

REQ-PLT-012 / CON-022: unsafe methods require an ``Idempotency-Key``; a
replay with the same key and the same request returns the original response;
the same key with a different request is a conflict.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Index, String, Text, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from cmms.config import get_settings
from cmms.platform.http.problem import problem_response
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.db import Base, IdMixin, JsonDict, TenantMixin, TimestampMixin, UTCDateTime, session_scope
from cmms.platform.kernel.errors import AppError, ErrorCode
from cmms.platform.kernel.time import utcnow

__all__ = ["IDEMPOTENCY_EXEMPT_PREFIXES", "IdempotencyMiddleware", "IdempotencyRecord", "purge_expired"]

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
RETENTION = timedelta(hours=24)
MAX_BODY_BYTES = 32 * 1024 * 1024

#: Endpoints where a client cannot reasonably supply a key (login, search ...)
IDEMPOTENCY_EXEMPT_PREFIXES: tuple[str, ...] = (
    "/api/v1/auth/",
    "/api/v1/search",
    "/api/v1/simulate",
    "/api/v1/health",
)


class IdempotencyRecord(Base, IdMixin, TenantMixin, TimestampMixin):
    """Stored outcome of one idempotent request."""

    __tablename__ = "idempotency_records"
    __table_args__ = (
        UniqueConstraint("tenant_id", "key", name="uq_idempotency_records_tenant_key"),
        Index("ix_idempotency_records_expires", "expires_at"),
    )

    key: Mapped[str] = mapped_column(String(255))
    method: Mapped[str] = mapped_column(String(16))
    path: Mapped[str] = mapped_column(String(512))
    request_hash: Mapped[str] = mapped_column(String(64))
    status_code: Mapped[int | None] = mapped_column(nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_headers: Mapped[JsonDict | None] = mapped_column(nullable=True)
    actor_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)


def _hash_request(method: str, path: str, query: str, body: bytes) -> str:
    digest = hashlib.sha256()
    digest.update(method.encode())
    digest.update(b"\n")
    digest.update(path.encode())
    digest.update(b"\n")
    digest.update(query.encode())
    digest.update(b"\n")
    digest.update(body)
    return digest.hexdigest()


def _lookup(tenant_id: uuid.UUID, key: str, request_hash: str) -> tuple[str, IdempotencyRecord | None]:
    """Return ``("replay"|"conflict"|"new"|"inflight", record)``."""
    with session_scope() as session:
        record = session.execute(
            select(IdempotencyRecord)
            .where(IdempotencyRecord.tenant_id == tenant_id, IdempotencyRecord.key == key)
            .execution_options(skip_tenant_filter=True)
        ).scalar_one_or_none()
        if record is None:
            return "new", None
        if record.request_hash != request_hash:
            return "conflict", None
        if record.status_code is None:
            return "inflight", None
        session.expunge(record)
        return "replay", record


def _reserve(tenant_id: uuid.UUID, key: str, method: str, path: str, request_hash: str, actor_id: str | None) -> bool:
    with session_scope() as session:
        session.add(
            IdempotencyRecord(
                tenant_id=tenant_id,
                key=key,
                method=method,
                path=path,
                request_hash=request_hash,
                actor_id=actor_id,
                expires_at=utcnow() + RETENTION,
            )
        )
        try:
            session.flush()
        except IntegrityError:
            session.rollback()
            return False
    return True


def _store(record_id: uuid.UUID, status_code: int, body: bytes, headers: dict[str, str]) -> None:
    with session_scope() as session:
        record = session.get(IdempotencyRecord, record_id, execution_options={"skip_tenant_filter": True})
        if record is None:  # pragma: no cover - deleted concurrently
            return
        record.status_code = status_code
        record.response_body = body.decode("utf-8", "replace")
        record.response_headers = headers


def _release(record_id: uuid.UUID) -> None:
    with session_scope() as session:
        record = session.get(IdempotencyRecord, record_id, execution_options={"skip_tenant_filter": True})
        if record is not None:
            session.delete(record)


def purge_expired(limit: int = 5000) -> int:
    """Delete expired idempotency records (called by the maintenance job)."""
    with session_scope() as session:
        rows = list(
            session.scalars(
                select(IdempotencyRecord)
                .where(IdempotencyRecord.expires_at <= utcnow())
                .limit(limit)
                .execution_options(skip_tenant_filter=True)
            )
        )
        for row in rows:
            session.delete(row)
        return len(rows)


class IdempotencyMiddleware:
    """ASGI middleware implementing the idempotency contract."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in UNSAFE_METHODS:
            await self.app(scope, receive, send)
            return
        path: str = scope["path"]
        if any(path.startswith(prefix) for prefix in IDEMPOTENCY_EXEMPT_PREFIXES):
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive)
        settings = get_settings()
        key = request.headers.get("idempotency-key")
        if not key:
            if not settings.enforce_idempotency_key:
                await self.app(scope, receive, send)
                return
            error = AppError(
                "This request must include an Idempotency-Key header.",
                code=ErrorCode.IDEMPOTENCY_KEY_REQUIRED,
                status=400,
                title="Idempotency key required",
            )
            await problem_response(error, instance=path)(scope, receive, send)
            return
        if len(key) > 255:
            error = AppError(
                "Idempotency-Key is too long.", code=ErrorCode.VALIDATION, status=422, title="Validation failed"
            )
            await problem_response(error, instance=path)(scope, receive, send)
            return

        body, receive_replay = await _buffer_body(receive)
        request_ctx = ctx.current_context()
        tenant_id = request_ctx.tenant_id
        if tenant_id is None:
            # Unauthenticated or public path: nothing to key on.
            await self.app(scope, receive_replay, send)
            return
        request_hash = _hash_request(scope["method"], path, scope.get("query_string", b"").decode(), body)
        outcome, record = await run_in_threadpool(_lookup, tenant_id, key, request_hash)
        if outcome == "replay" and record is not None:
            headers = dict(record.response_headers or {})
            headers["Idempotent-Replayed"] = "true"
            response = Response(
                content=record.response_body or "",
                status_code=record.status_code or 200,
                media_type=headers.pop("content-type", "application/json"),
                headers=headers,
            )
            await response(scope, receive_replay, send)
            return
        if outcome in {"conflict", "inflight"}:
            detail = (
                "The Idempotency-Key was already used with a different request."
                if outcome == "conflict"
                else "A request with this Idempotency-Key is still in progress."
            )
            error = AppError(detail, code=ErrorCode.IDEMPOTENCY_CONFLICT, status=409, title="Idempotency conflict")
            await problem_response(error, instance=path)(scope, receive_replay, send)
            return
        actor_id = str(request_ctx.principal.id) if request_ctx.principal else None
        reserved = await run_in_threadpool(_reserve, tenant_id, key, scope["method"], path, request_hash, actor_id)
        if not reserved:
            error = AppError(
                "A request with this Idempotency-Key is still in progress.",
                code=ErrorCode.IDEMPOTENCY_CONFLICT,
                status=409,
                title="Idempotency conflict",
            )
            await problem_response(error, instance=path)(scope, receive_replay, send)
            return
        with session_scope() as session:
            record_id = session.execute(
                select(IdempotencyRecord.id)
                .where(IdempotencyRecord.tenant_id == tenant_id, IdempotencyRecord.key == key)
                .execution_options(skip_tenant_filter=True)
            ).scalar_one()

        status_holder: dict[str, Any] = {"status": 500, "headers": {}, "chunks": [], "streaming": False}

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_holder["status"] = message["status"]
                status_holder["headers"] = {k.decode(): v.decode() for k, v in message.get("headers", [])}
                if status_holder["headers"].get("content-type", "").startswith("text/event-stream"):
                    status_holder["streaming"] = True
            elif message["type"] == "http.response.body" and not status_holder["streaming"]:
                status_holder["chunks"].append(message.get("body", b""))
            await send(message)

        try:
            await self.app(scope, receive_replay, send_wrapper)
        except Exception:
            await run_in_threadpool(_release, record_id)
            raise
        if status_holder["streaming"]:
            await run_in_threadpool(_release, record_id)
            return
        if status_holder["status"] >= 500:
            # Server errors are retryable: do not pin the key to a failure.
            await run_in_threadpool(_release, record_id)
            return
        stored_headers = {
            name: value
            for name, value in status_holder["headers"].items()
            if name in {"content-type", "etag", "location", "content-language"}
        }
        await run_in_threadpool(
            _store, record_id, status_holder["status"], b"".join(status_holder["chunks"]), stored_headers
        )


async def _buffer_body(receive: Receive) -> tuple[bytes, Receive]:
    """Read the whole request body and return a replaying ``receive``."""
    chunks: list[bytes] = []
    total = 0
    while True:
        message = await receive()
        if message["type"] == "http.request":
            chunk = message.get("body", b"")
            total += len(chunk)
            if total > MAX_BODY_BYTES:
                raise AppError(
                    "Request body is too large.", code=ErrorCode.VALIDATION, status=413, title="Payload too large"
                )
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        elif message["type"] == "http.disconnect":  # pragma: no cover - client vanished
            break
    body = b"".join(chunks)
    sent = False

    async def replay() -> Message:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    return body, replay
