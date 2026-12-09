"""RFC 9457 problem details and exception handlers (REQ-PLT-014)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import AppError, ErrorCode

__all__ = ["problem_response", "register_exception_handlers"]

logger = logging.getLogger(__name__)

_STATUS_CODES = {
    400: ErrorCode.VALIDATION,
    401: ErrorCode.UNAUTHORIZED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    409: ErrorCode.CONFLICT,
    412: ErrorCode.PRECONDITION_FAILED,
    422: ErrorCode.VALIDATION,
    429: ErrorCode.RATE_LIMITED,
    503: ErrorCode.DEPENDENCY_UNAVAILABLE,
}


def problem_response(
    error: AppError,
    *,
    instance: str | None = None,
    trace_id: str | None = None,
    locale: str | None = None,
) -> JSONResponse:
    """Render an :class:`AppError` as ``application/problem+json``."""
    request_ctx = ctx.current_context()
    body = error.problem(instance=instance, trace_id=trace_id or (request_ctx.trace_id or None))
    body["locale"] = locale or request_ctx.locale
    return JSONResponse(
        status_code=error.status,
        content=body,
        media_type="application/problem+json",
        headers=error.headers or None,
    )


def _validation_errors(exc: RequestValidationError) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    for item in exc.errors():
        location = [str(part) for part in item.get("loc", ()) if part not in {"body", "query", "path", "header"}]
        errors.append(
            {
                "field": ".".join(location) or "body",
                "code": str(item.get("type", "invalid")),
                "message": str(item.get("msg", "")),
            }
        )
    return errors


def register_exception_handlers(app: FastAPI) -> None:
    """Install handlers so every error leaves the API as problem details."""

    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError) -> JSONResponse:
        return problem_response(exc, instance=request.url.path)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        error = AppError(
            "Request validation failed.",
            code=ErrorCode.VALIDATION,
            status=422,
            title="Validation failed",
            errors=_validation_errors(exc),
        )
        return problem_response(error, instance=request.url.path)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        error = AppError(
            str(exc.detail),
            code=_STATUS_CODES.get(exc.status_code, ErrorCode.INTERNAL),
            status=exc.status_code,
            title="HTTP error",
        )
        return problem_response(error, instance=request.url.path)

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        request_ctx = ctx.current_context()
        logger.exception("unhandled error", extra={"path": request.url.path, "trace_id": request_ctx.trace_id})
        error = AppError(
            "An unexpected error occurred. The trace id identifies this request in the logs.",
            code=ErrorCode.INTERNAL,
            status=500,
            title="Internal server error",
        )
        return problem_response(error, instance=request.url.path)
