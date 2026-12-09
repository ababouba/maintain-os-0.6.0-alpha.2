"""Generic CRUD router factory.

Produces a fully documented, permission-checked, audited REST resource from a
:class:`~cmms.platform.kernel.crud.CrudConfig`.  Modules compose these routers
with their own domain endpoints.
"""

from __future__ import annotations

import inspect
import uuid
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import Uuid, select
from sqlalchemy.orm import Session

from cmms.platform.audit.models import AuditEvent
from cmms.platform.http.deps import PermissionRoute, get_db, get_principal, requires
from cmms.platform.http.etag import check_if_match, etag_headers
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.crud import CrudConfig, CrudService
from cmms.platform.kernel.errors import ValidationError
from cmms.platform.kernel.schemas import Page

__all__ = ["AuditEventRead", "build_crud_router"]


class AuditEventRead(BaseModel):
    """Public representation of one audit entry."""

    id: uuid.UUID
    seq: int
    occurred_at: datetime
    actor_type: str
    actor_id: str | None
    actor_name: str | None
    on_behalf_of: str | None
    delegation_id: str | None
    agent_id: str | None
    agent_version: str | None
    trace_id: str | None
    source: str
    action: str
    entity_type: str
    entity_id: str
    reason: str | None
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    context: dict[str, Any] | None
    prev_hash: str
    entry_hash: str

    model_config = {"from_attributes": True}


def _filter_annotation(column: Any) -> Any:
    col_type = column.type
    enum_cls = getattr(col_type, "enum_class", None)
    if enum_cls is not None:
        return enum_cls
    if isinstance(col_type, Uuid):
        return uuid.UUID
    try:
        python_type = col_type.python_type
    except NotImplementedError:  # pragma: no cover
        return str
    if python_type in (datetime, date, bool, int, Decimal):
        return python_type
    return str


def _filter_dependency(config: CrudConfig, columns: dict[str, Any]) -> Callable[..., dict[str, Any]]:
    parameters = []
    for name in config.filter_fields:
        column = columns.get(name)
        if column is None:  # pragma: no cover - configuration error
            continue
        annotation = _filter_annotation(column) | None
        parameters.append(
            inspect.Parameter(
                name,
                inspect.Parameter.KEYWORD_ONLY,
                default=Query(None, description=f"Exact match on {name}."),
                annotation=annotation,
            )
        )

    def dependency(**kwargs: Any) -> dict[str, Any]:
        return kwargs

    dependency.__signature__ = inspect.Signature(parameters)  # type: ignore[attr-defined]
    return dependency


def build_crud_router(config: CrudConfig, service: CrudService | None = None) -> APIRouter:
    """Build the REST router for one resource."""
    svc = service or CrudService(config)
    schemas = config.schemas
    permission = config.permission
    router = APIRouter(prefix=f"/{config.prefix}", tags=[config.tag], route_class=PermissionRoute)
    filters_dep = _filter_dependency(config, svc.columns)
    page_model = Page[schemas.read]  # type: ignore[name-defined]
    singular = config.entity.replace("_", " ")

    @router.get("", response_model=page_model, summary=f"List {singular} records")
    @requires(f"{permission}.read")
    def list_items(
        filters: dict[str, Any] = Depends(filters_dep),
        q: str | None = Query(None, description="Case-insensitive search across the searchable fields."),
        limit: int = Query(50, ge=1, le=500),
        cursor: str | None = Query(None, description="Opaque keyset cursor from a previous page."),
        order: str | None = Query(None, description="Sort field; prefix with '-' for descending."),
        include_total: bool = Query(False),
        include_deleted: bool = Query(False),
        _principal: ctx.Principal = Depends(get_principal),
        session: Session = Depends(get_db),
    ) -> Any:
        return svc.list(
            session,
            filters=filters,
            q=q,
            limit=limit,
            cursor=cursor,
            order=order,
            include_total=include_total,
            include_deleted=include_deleted,
        )

    @router.get("/{item_id}", response_model=schemas.read, summary=f"Get one {singular} record")
    @requires(f"{permission}.read")
    def get_item(
        item_id: uuid.UUID,
        response: Response,
        include_deleted: bool = Query(False),
        _principal: ctx.Principal = Depends(get_principal),
        session: Session = Depends(get_db),
    ) -> Any:
        instance = svc.get(session, item_id, include_deleted=include_deleted)
        response.headers.update(etag_headers(instance))
        return instance

    if config.allow_create:

        @router.post("", response_model=schemas.read, status_code=201, summary=f"Create a {singular} record")
        @requires(f"{permission}.create")
        def create_item(
            payload: Any,
            request: Request,
            response: Response,
            _principal: ctx.Principal = Depends(get_principal),
            session: Session = Depends(get_db),
        ) -> Any:
            instance = svc.create(session, payload.model_dump(exclude_unset=True))
            response.headers.update(etag_headers(instance))
            response.headers["Location"] = f"{request.url.path.rstrip('/')}/{instance.id}"
            return instance

        create_item.__annotations__["payload"] = schemas.create

    if config.allow_update:

        @router.patch("/{item_id}", response_model=schemas.read, summary=f"Update a {singular} record")
        @requires(f"{permission}.update")
        def update_item(
            item_id: uuid.UUID,
            payload: Any,
            request: Request,
            response: Response,
            reason: str | None = Query(None, description="Reason for the change (recorded in the audit trail)."),
            _principal: ctx.Principal = Depends(get_principal),
            session: Session = Depends(get_db),
        ) -> Any:
            instance = svc.get(session, item_id)
            check_if_match(request, instance)
            instance = svc.update(session, instance, payload.model_dump(exclude_unset=True), reason=reason)
            response.headers.update(etag_headers(instance))
            return instance

        update_item.__annotations__["payload"] = schemas.update

    if config.allow_delete:

        @router.delete("/{item_id}", status_code=204, summary=f"Delete a {singular} record")
        @requires(f"{permission}.delete")
        def delete_item(
            item_id: uuid.UUID,
            request: Request,
            reason: str | None = Query(None, description="Reason for the deletion (recorded in the audit trail)."),
            _principal: ctx.Principal = Depends(get_principal),
            session: Session = Depends(get_db),
        ) -> Response:
            instance = svc.get(session, item_id)
            check_if_match(request, instance)
            svc.delete(session, instance, reason=reason)
            return Response(status_code=204)

    if config.audit:

        @router.get(
            "/{item_id}/history",
            response_model=list[AuditEventRead],
            summary=f"Audit history of a {singular} record",
        )
        @requires(f"{permission}.read")
        def item_history(
            item_id: uuid.UUID,
            limit: int = Query(100, ge=1, le=1000),
            _principal: ctx.Principal = Depends(get_principal),
            session: Session = Depends(get_db),
        ) -> Any:
            svc.get(session, item_id, include_deleted=True)
            stmt = (
                select(AuditEvent)
                .where(AuditEvent.entity_type == config.entity, AuditEvent.entity_id == str(item_id))
                .order_by(AuditEvent.seq.desc())
                .limit(limit)
            )
            return list(session.scalars(stmt))

    return router


def uuid_param(value: str) -> uuid.UUID:
    """Parse a UUID path parameter with a problem-details error."""
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise ValidationError(f"Invalid identifier: {value!r}") from exc
