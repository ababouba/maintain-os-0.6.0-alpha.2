"""Observability: OpenTelemetry traces, structured logs, redaction (REQ-OPS-001).

The module is safe to import without OpenTelemetry installed: it falls back
to no-op tracers.  Logs are JSON by default, carry the request trace id and
redact secret-looking values (CON-040).
"""

from __future__ import annotations

import json
import logging
import re
import sys
from typing import Any

from cmms.platform.kernel import context as ctx

__all__ = [
    "configure_logging",
    "configure_telemetry",
    "get_tracer",
    "instrument_app",
    "instrument_engine",
    "trace_id_filter",
]

_SECRET_KEYS = re.compile(
    r"(password|secret|token|authorization|api[_-]?key|cookie|credential|private[_-]?key)", re.IGNORECASE
)
_REDACTED = "[REDACTED]"

_configured = False


class RedactingFilter(logging.Filter):
    """Redact secret-looking values in log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        for key, value in list(record.__dict__.items()):
            if _SECRET_KEYS.search(str(key)) or (isinstance(value, str) and _looks_secret(value)):
                record.__dict__[key] = _REDACTED
        if record.args:
            record.args = tuple(_REDACTED if _looks_secret(str(arg)) else arg for arg in record.args)
        return True


def _looks_secret(value: str) -> bool:
    lowered = value.lower()
    return lowered.startswith("bearer ") or lowered.startswith("cmmsk_") or "-----begin" in lowered


class JsonFormatter(logging.Formatter):
    """One JSON object per log line with trace and tenant correlation."""

    def format(self, record: logging.LogRecord) -> str:
        request = ctx.current_context()
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if request.trace_id:
            payload["trace_id"] = request.trace_id
        if request.tenant_id:
            payload["tenant_id"] = str(request.tenant_id)
        if request.principal:
            payload["actor"] = {"kind": request.principal.kind, "id": str(request.principal.id)}
        for key, value in record.__dict__.items():
            if key not in logging.LogRecord("", 0, "", 0, "", (), None).__dict__ and key not in {
                "message",
                "asctime",
                "taskName",
            }:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def trace_id_filter() -> logging.Filter:
    """Filter that copies the active trace id onto the record."""

    class _Filter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            record.trace_id = ctx.current_context().trace_id
            return True

    return _Filter()


def configure_logging(level: str = "INFO", fmt: str = "json") -> None:
    """Configure root logging once per process."""
    root = logging.getLogger()
    if getattr(root, "_cmms_configured", False):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if fmt == "json" else logging.Formatter("%(levelname)s %(name)s %(message)s"))
    handler.addFilter(RedactingFilter())
    handler.addFilter(trace_id_filter())
    root.handlers = [handler]
    root.setLevel(level.upper())
    root._cmms_configured = True  # type: ignore[attr-defined]
    for noisy in ("uvicorn.access", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def configure_telemetry() -> None:
    """Set up the OpenTelemetry tracer provider when enabled."""
    global _configured
    if _configured:
        return
    _configured = True
    from cmms.config import get_settings

    settings = get_settings()
    if not settings.otel_enabled:
        return
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError:  # pragma: no cover - optional dependency
        logging.getLogger(__name__).warning("OpenTelemetry SDK not installed; tracing disabled")
        return
    resource = Resource.create({"service.name": settings.otel_service_name, "service.version": _version()})
    provider = TracerProvider(resource=resource)
    if settings.otel_exporter_otlp_endpoint:
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)))
    trace.set_tracer_provider(provider)


def _version() -> str:
    from cmms import __version__

    return __version__


def get_tracer() -> Any:
    """Return a tracer (no-op when telemetry is not configured)."""
    try:
        from opentelemetry import trace
    except ImportError:  # pragma: no cover
        return _NoopTracer()
    return trace.get_tracer("agentic-cmms")


class _NoopSpan:
    def __enter__(self) -> _NoopSpan:
        return self

    def __exit__(self, *_exc: Any) -> None:
        return None

    def set_attribute(self, *_args: Any, **_kwargs: Any) -> None:
        return None

    def add_event(self, *_args: Any, **_kwargs: Any) -> None:
        return None

    def record_exception(self, *_args: Any, **_kwargs: Any) -> None:
        return None

    def set_status(self, *_args: Any, **_kwargs: Any) -> None:
        return None


class _NoopTracer:
    def start_as_current_span(self, *_args: Any, **_kwargs: Any) -> _NoopSpan:
        return _NoopSpan()

    def start_span(self, *_args: Any, **_kwargs: Any) -> _NoopSpan:
        return _NoopSpan()


def instrument_app(app: Any) -> None:
    """Instrument a FastAPI app (no-op when telemetry is disabled)."""
    from cmms.config import get_settings

    if not get_settings().otel_enabled:
        return
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app, excluded_urls="/api/v1/health,/api/v1/version")
    except ImportError:  # pragma: no cover
        logging.getLogger(__name__).warning("FastAPI instrumentation unavailable")


def instrument_engine(engine: Any) -> None:
    """Instrument a SQLAlchemy engine (no-op when telemetry is disabled)."""
    from cmms.config import get_settings

    if not get_settings().otel_enabled:
        return
    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

        SQLAlchemyInstrumentor().instrument(engine=engine)
    except ImportError:  # pragma: no cover
        logging.getLogger(__name__).warning("SQLAlchemy instrumentation unavailable")
