"""Rate limiting and abuse protection (REQ-SEC-011).

A sliding-window limiter keyed by principal (or client IP for anonymous
requests).  The store is in-process; multi-process deployments should put a
shared limiter in front of the API (documented in ``docs/operations``).
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from typing import Any

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from cmms.config import get_settings
from cmms.platform.http.problem import problem_response
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import RateLimitedError

__all__ = ["RateLimitMiddleware", "SlidingWindowLimiter"]


class SlidingWindowLimiter:
    """Thread-safe sliding window counter."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: float = 60.0) -> tuple[bool, int, float]:
        """Register one request; return ``(allowed, remaining, reset_seconds)``."""
        now = time.monotonic()
        with self._lock:
            bucket = self._events.setdefault(key, deque())
            while bucket and now - bucket[0] >= window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                reset = window_seconds - (now - bucket[0])
                return False, 0, max(reset, 0.0)
            bucket.append(now)
            remaining = limit - len(bucket)
            reset = window_seconds - (now - bucket[0]) if bucket else window_seconds
            return True, remaining, max(reset, 0.0)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


class RateLimitMiddleware:
    """ASGI middleware applying per-principal and per-IP limits."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.limiter = SlidingWindowLimiter()

    def _key_and_limit(self, request: Request) -> tuple[str, int]:
        settings = get_settings()
        path = request.url.path
        principal = ctx.current_context().principal
        if path.startswith("/api/v1/auth/"):
            limit = settings.auth_rate_limit_per_minute
            key = f"auth:{request.client.host if request.client else 'unknown'}"
            return key, limit
        if principal is None:
            return f"ip:{request.client.host if request.client else 'unknown'}", settings.rate_limit_per_minute
        custom = principal.attributes.get("rate_limit_per_minute")
        limit = int(custom) if isinstance(custom, int) and custom > 0 else settings.rate_limit_per_minute
        return f"{principal.kind}:{principal.id}", limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive)
        if not request.url.path.startswith("/api/"):
            await self.app(scope, receive, send)
            return
        key, limit = self._key_and_limit(request)
        allowed, remaining, reset = self.limiter.hit(key, limit)
        if not allowed:
            error = RateLimitedError(retry_after=max(1, math.ceil(reset)))
            await problem_response(error, instance=request.url.path)(scope, receive, send)
            return

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend(
                    [
                        (b"x-ratelimit-limit", str(limit).encode()),
                        (b"x-ratelimit-remaining", str(remaining).encode()),
                        (b"x-ratelimit-reset", str(math.ceil(reset)).encode()),
                    ]
                )
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_wrapper)


def rate_limit_headers(limit: int, remaining: int, reset: float) -> dict[str, Any]:  # pragma: no cover - helper
    return {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(math.ceil(reset)),
    }
