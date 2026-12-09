"""Request context middleware (trace id, locale, authentication).

Pure ASGI middleware so the context variable is set in the same task that
runs the endpoint (no context copying surprises).
"""

from __future__ import annotations

import uuid
from typing import Any

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from cmms.config import get_settings
from cmms.platform.http.auth import authenticate_request, is_public_path
from cmms.platform.http.problem import problem_response
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import AppError
from cmms.platform.telemetry import get_tracer

__all__ = ["ContextMiddleware", "negotiate_locale", "trace_id_from_headers"]


def trace_id_from_headers(headers: Any) -> str:
    """Use the caller's trace id when present (W3C ``traceparent`` or ``X-Trace-Id``)."""
    explicit = headers.get("x-trace-id")
    if explicit and len(explicit) <= 64:
        return explicit
    traceparent = headers.get("traceparent")
    if traceparent:
        parts = traceparent.split("-")
        if len(parts) == 4 and len(parts[1]) == 32:
            return parts[1]
    return uuid.uuid4().hex


def negotiate_locale(header: str | None, supported: list[str], default: str) -> str:
    """Pick the best supported locale from an ``Accept-Language`` header."""
    if not header:
        return default
    candidates: list[tuple[float, str]] = []
    for item in header.split(","):
        token, _, params = item.strip().partition(";")
        token = token.strip()
        if not token:
            continue
        quality = 1.0
        if params.startswith("q="):
            try:
                quality = float(params[2:])
            except ValueError:
                quality = 0.0
        candidates.append((quality, token))
    candidates.sort(key=lambda pair: -pair[0])
    for _quality, token in candidates:
        if token in supported:
            return token
        base = token.split("-")[0]
        for locale in supported:
            if locale == base or locale.startswith(f"{base}-"):
                return locale
    return default


class ContextMiddleware:
    """Establish the :class:`RequestContext` for every HTTP request."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive)
        settings = get_settings()
        trace_id = trace_id_from_headers(request.headers)
        locale = negotiate_locale(
            request.headers.get("accept-language"),
            settings.supported_locales,
            settings.default_locale,
        )
        principal: ctx.Principal | None = None
        extras: dict[str, Any] = {}
        if not is_public_path(request.url.path):
            try:
                principal, extras = await run_in_threadpool(authenticate_request, request)
            except AppError as exc:
                response = problem_response(exc, instance=request.url.path, trace_id=trace_id, locale=locale)
                await response(scope, receive, send)
                return
        request_ctx = ctx.RequestContext(
            trace_id=trace_id,
            tenant_id=principal.tenant_id if principal else None,
            principal=principal,
            locale=locale,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            source="api",
            **extras,
        )
        scope.setdefault("state", {})
        scope["state"]["context"] = request_ctx
        scope["state"]["principal"] = principal
        token = ctx.use_context(request_ctx)
        tracer = get_tracer()
        try:
            with tracer.start_as_current_span(
                f"{request.method} {request.url.path}",
                attributes={
                    "http.method": request.method,
                    "http.route": request.url.path,
                    "cmms.tenant_id": str(request_ctx.tenant_id) if request_ctx.tenant_id else "",
                    "cmms.trace_id": trace_id,
                },
            ):

                async def send_wrapper(message: Message) -> None:
                    if message["type"] == "http.response.start":
                        headers = list(message.get("headers", []))
                        headers.append((b"x-trace-id", trace_id.encode()))
                        headers.append((b"content-language", locale.encode()))
                        message = {**message, "headers": headers}
                    await send(message)

                await self.app(scope, receive, send_wrapper)
        finally:
            ctx.reset_context(token)


def health_response() -> Response:  # pragma: no cover - trivial helper
    return Response(content='{"status":"ok"}', media_type="application/json")
