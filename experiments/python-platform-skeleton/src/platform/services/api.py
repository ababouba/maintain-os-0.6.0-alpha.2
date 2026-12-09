"""HTTP API for the shared platform services."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.http.crud_router import build_crud_router
from cmms.platform.http.deps import PermissionRoute, get_db, get_principal, requires
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.crud import CrudConfig, CrudService
from cmms.platform.kernel.errors import NotFoundError, ValidationError
from cmms.platform.kernel.schemas import FieldOverride, SchemaSpec, make_schemas
from cmms.platform.services import bulk, files, search, social, webhooks
from cmms.platform.services import core as svc_core
from cmms.platform.services import settings as svc_settings
from cmms.platform.services.importers import exporters, importers
from cmms.platform.services.models import (
    Attachment,
    Calendar,
    CodeMapping,
    CodeSet,
    CodeValue,
    CustomFieldDefinition,
    FeatureFlag,
    ImportJob,
    LineageRecord,
    NumberSequence,
    RetentionPolicy,
    SettingScope,
    Webhook,
    WebhookDelivery,
)

__all__ = ["router"]

router = APIRouter(tags=["platform:services"], route_class=PermissionRoute)


def _crud(
    model: type[Any],
    prefix: str,
    permission: str,
    *,
    name: str,
    search_fields: tuple[str, ...] = (),
    filter_fields: tuple[str, ...] = (),
    order_fields: tuple[str, ...] = (),
    default_order: str = "-created_at",
    fields: dict[str, FieldOverride] | None = None,
    read_exclude: frozenset[str] = frozenset(),
    **kwargs: Any,
) -> CrudService:
    schemas = make_schemas(SchemaSpec(model=model, name=name, fields=fields or {}, read_exclude=read_exclude))
    config = CrudConfig(
        model=model,
        schemas=schemas,
        prefix=prefix,
        tag="platform:services",
        permission=permission,
        search_fields=search_fields,
        filter_fields=filter_fields,
        order_fields=order_fields,
        default_order=default_order,
        **kwargs,
    )
    return CrudService(config)


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
settings_router = APIRouter(prefix="/platform/settings", tags=["platform:settings"], route_class=PermissionRoute)


class SettingValue(BaseModel):
    value: Any
    scope_type: SettingScope = SettingScope.TENANT
    scope_id: uuid.UUID | None = None
    reason: str | None = None


@settings_router.get("/catalog", summary="Settings registry")
@requires("platform.setting.read")
def settings_catalog() -> list[dict[str, Any]]:
    return [
        {
            "id": definition.id,
            "area": definition.area,
            "label": definition.label,
            "scopes": list(definition.scopes),
            "default": definition.default,
            "note": definition.note,
            "sensitive": svc_settings.is_sensitive(definition.id),
        }
        for definition in svc_settings.catalog().values()
    ]


@settings_router.get("/effective", summary="Effective settings for a scope")
@requires("platform.setting.read")
def effective(
    site_id: uuid.UUID | None = None,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    from cmms.platform.tenancy.models import Tenant

    tenant = session.get(Tenant, ctx.require_tenant_id())
    return svc_settings.effective_settings(session, site_id=site_id, tenant_settings=tenant.settings if tenant else {})


@settings_router.get("/{key}", summary="Get one setting")
@requires("platform.setting.read")
def get_setting(
    key: str,
    site_id: uuid.UUID | None = None,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    value = svc_settings.get_setting(session, key, site_id=site_id)
    definition = svc_settings.catalog().get(key)
    return {
        "key": key,
        "value": value,
        "default": definition.default if definition else None,
        "sensitive": svc_settings.is_sensitive(key),
    }


@settings_router.put("/{key}", summary="Set one setting")
@requires("platform.setting.update")
def put_setting(
    key: str,
    payload: SettingValue,
    principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    row = svc_settings.set_setting(
        session,
        key,
        payload.value,
        scope_type=payload.scope_type,
        scope_id=payload.scope_id,
        reason=payload.reason,
    )
    return {
        "id": str(row.id),
        "key": key,
        "scope_type": row.scope_type.value,
        "scope_id": str(row.scope_id) if row.scope_id else None,
    }


@settings_router.get("/{key}/history", summary="Change history of a setting")
@requires("platform.setting.read")
def setting_history(
    key: str,
    limit: int = Query(50, ge=1, le=500),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    from cmms.platform.audit.models import AuditEvent

    rows = session.scalars(
        select(AuditEvent)
        .where(AuditEvent.action == "platform.setting.changed", AuditEvent.after["key"].as_string() == key)
        .order_by(AuditEvent.seq.desc())
        .limit(limit)
    )
    return [
        {
            "seq": row.seq,
            "occurred_at": row.occurred_at.isoformat(),
            "actor": row.actor_name or row.actor_id,
            "reason": row.reason,
            "before": row.before,
            "after": row.after,
        }
        for row in rows
    ]


router.include_router(settings_router)

# ---------------------------------------------------------------------------
# Generic configuration resources
# ---------------------------------------------------------------------------
flag_service = _crud(
    FeatureFlag,
    "platform/feature-flags",
    "platform.feature_flag",
    name="FeatureFlag",
    search_fields=("key", "description"),
    filter_fields=("key", "enabled", "scope_type", "is_kill_switch"),
    default_order="key",
)
custom_field_service = _crud(
    CustomFieldDefinition,
    "platform/custom-fields",
    "platform.custom_field",
    name="CustomFieldDefinition",
    search_fields=("key",),
    filter_fields=("entity_type", "field_type", "is_active"),
    default_order="entity_type",
)
calendar_service = _crud(
    Calendar,
    "platform/calendars",
    "platform.calendar",
    name="Calendar",
    search_fields=("name",),
    filter_fields=("site_id", "is_default", "is_active"),
    default_order="name",
)
code_set_service = _crud(
    CodeSet,
    "platform/code-sets",
    "platform.codeset",
    name="CodeSet",
    search_fields=("code", "name"),
    filter_fields=("code", "is_active", "is_system"),
    default_order="code",
)
code_value_service = _crud(
    CodeValue,
    "platform/code-values",
    "platform.codeset",
    name="CodeValue",
    search_fields=("code",),
    filter_fields=("code_set_id", "code", "is_active"),
    default_order="sort_order",
)
code_mapping_service = _crud(
    CodeMapping,
    "platform/code-mappings",
    "platform.codeset",
    name="CodeMapping",
    filter_fields=("code_value_id", "external_system"),
)
sequence_service = _crud(
    NumberSequence,
    "platform/number-sequences",
    "platform.sequence",
    name="NumberSequence",
    filter_fields=("entity_type", "site_id", "year"),
    default_order="entity_type",
    allow_create=False,
    allow_update=False,
    allow_delete=False,
)
retention_service = _crud(
    RetentionPolicy,
    "platform/retention-policies",
    "platform.retention",
    name="RetentionPolicy",
    filter_fields=("entity_type", "is_active"),
    default_order="entity_type",
)
webhook_service = _crud(
    Webhook,
    "platform/webhooks",
    "platform.webhook",
    name="Webhook",
    search_fields=("name", "url"),
    filter_fields=("is_active",),
    read_exclude=frozenset({"secret"}),
    default_order="name",
)
lineage_service = _crud(
    LineageRecord,
    "platform/lineage",
    "platform.lineage",
    name="LineageRecord",
    filter_fields=("source_type", "target_type", "target_id", "agent_id"),
    allow_create=False,
    allow_update=False,
    allow_delete=False,
)
import_job_service = _crud(
    ImportJob,
    "platform/import-jobs",
    "platform.import",
    name="ImportJob",
    filter_fields=("entity_type", "status", "mode"),
    allow_create=False,
    allow_update=False,
    allow_delete=False,
)

for _service in (
    flag_service,
    custom_field_service,
    calendar_service,
    code_set_service,
    code_value_service,
    code_mapping_service,
    sequence_service,
    retention_service,
    webhook_service,
    lineage_service,
    import_job_service,
):
    router.include_router(build_crud_router(_service.config, _service))


@router.get("/platform/code-sets/{code}/values", summary="Values of a code set")
@requires("platform.codeset.read")
def code_set_values(
    code: str,
    locale: str = "en",
    include_inactive: bool = False,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return svc_core.list_code_values(session, code, locale=locale, include_inactive=include_inactive)


@router.get("/platform/feature-flags/{key}/enabled", summary="Resolve a feature flag")
@requires("platform.feature_flag.read")
def flag_state(
    key: str,
    site_id: uuid.UUID | None = None,
    principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"key": key, "enabled": svc_core.is_enabled(session, key, site_id=site_id, user_id=principal.id)}


# ---------------------------------------------------------------------------
# Tags, comments, watchers, attachments, activity (any entity)
# ---------------------------------------------------------------------------
entity_router = APIRouter(prefix="/platform/entities", tags=["platform:social"], route_class=PermissionRoute)


class TagRequest(BaseModel):
    tag: str = Field(min_length=1, max_length=64)


class CommentRequest(BaseModel):
    body: str = Field(min_length=1, max_length=20_000)
    parent_id: uuid.UUID | None = None
    classification: str = "internal"


class CommentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=20_000)


class AttachmentRead(BaseModel):
    id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    file_name: str
    mime_type: str
    size_bytes: int
    sha256: str
    scan_status: str
    classification: str
    description: str | None
    created_at: Any
    created_by: uuid.UUID | None

    model_config = {"from_attributes": True}


@entity_router.get("/{entity_type}/{entity_id}/tags", summary="List tags")
@requires("platform.tag.read")
def get_tags(
    entity_type: str,
    entity_id: uuid.UUID,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[str]:
    return social.list_tags(session, entity_type, entity_id)


@entity_router.post("/{entity_type}/{entity_id}/tags", status_code=201, summary="Add a tag")
@requires("platform.tag.create")
def post_tag(
    entity_type: str,
    entity_id: uuid.UUID,
    payload: TagRequest,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    row = social.add_tag(session, entity_type, entity_id, payload.tag)
    return {"id": str(row.id), "tag": row.tag}


@entity_router.delete("/{entity_type}/{entity_id}/tags/{tag}", status_code=204, summary="Remove a tag")
@requires("platform.tag.delete")
def delete_tag(
    entity_type: str,
    entity_id: uuid.UUID,
    tag: str,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> None:
    social.remove_tag(session, entity_type, entity_id, tag)


@entity_router.get("/{entity_type}/{entity_id}/comments", summary="List comments")
@requires("platform.comment.read")
def get_comments(
    entity_type: str,
    entity_id: uuid.UUID,
    limit: int = Query(100, ge=1, le=1000),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return [
        {
            "id": str(comment.id),
            "body": comment.body,
            "mentions": comment.mentions,
            "parent_id": str(comment.parent_id) if comment.parent_id else None,
            "author_id": str(comment.created_by) if comment.created_by else None,
            "is_edited": comment.is_edited,
            "created_at": comment.created_at.isoformat(),
        }
        for comment in social.list_comments(session, entity_type, entity_id, limit=limit)
    ]


@entity_router.post("/{entity_type}/{entity_id}/comments", status_code=201, summary="Add a comment")
@requires("platform.comment.create")
def post_comment(
    entity_type: str,
    entity_id: uuid.UUID,
    payload: CommentRequest,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    comment = social.add_comment(
        session,
        entity_type,
        entity_id,
        payload.body,
        parent_id=payload.parent_id,
        classification=payload.classification,
    )
    return {"id": str(comment.id), "mentions": comment.mentions}


@entity_router.patch("/comments/{comment_id}", summary="Edit a comment")
@requires("platform.comment.update")
def patch_comment(
    comment_id: uuid.UUID,
    payload: CommentUpdate,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    comment = social.edit_comment(session, comment_id, payload.body)
    return {"id": str(comment.id), "is_edited": comment.is_edited}


@entity_router.get("/{entity_type}/{entity_id}/watchers", summary="List watchers")
@requires("platform.comment.read")
def get_watchers(
    entity_type: str,
    entity_id: uuid.UUID,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[str]:
    return [str(user_id) for user_id in social.list_watchers(session, entity_type, entity_id)]


@entity_router.post("/{entity_type}/{entity_id}/watch", status_code=201, summary="Watch an entity")
@requires("platform.comment.create")
def post_watch(
    entity_type: str,
    entity_id: uuid.UUID,
    principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    row = social.watch(session, entity_type, entity_id, principal.id)
    return {"id": str(row.id), "user_id": str(row.user_id)}


@entity_router.delete("/{entity_type}/{entity_id}/watch", status_code=204, summary="Stop watching")
@requires("platform.comment.create")
def delete_watch(
    entity_type: str,
    entity_id: uuid.UUID,
    principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> None:
    social.unwatch(session, entity_type, entity_id, principal.id)


@entity_router.get("/{entity_type}/{entity_id}/activity", summary="Activity feed of an entity")
@requires("platform.comment.read")
def get_activity(
    entity_type: str,
    entity_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=500),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return social.activity_feed(session, entity_type, entity_id, limit=limit)


@entity_router.get(
    "/{entity_type}/{entity_id}/attachments", response_model=list[AttachmentRead], summary="List attachments"
)
@requires("platform.attachment.read")
def get_attachments(
    entity_type: str,
    entity_id: uuid.UUID,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[Attachment]:
    return list(
        session.scalars(
            select(Attachment)
            .where(
                Attachment.entity_type == entity_type,
                Attachment.entity_id == entity_id,
                Attachment.is_deleted.is_(False),
            )
            .order_by(Attachment.created_at.desc())
        )
    )


@entity_router.post(
    "/{entity_type}/{entity_id}/attachments",
    response_model=AttachmentRead,
    status_code=201,
    summary="Upload an attachment",
)
@requires("platform.attachment.create")
async def post_attachment(
    entity_type: str,
    entity_id: uuid.UUID,
    file: UploadFile = File(...),
    classification: str = Form("internal"),
    description: str | None = Form(None),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Attachment:
    data = await file.read()
    return files.upload_attachment(
        session,
        entity_type=entity_type,
        entity_id=entity_id,
        file_name=file.filename or "upload.bin",
        mime_type=file.content_type or "application/octet-stream",
        data=data,
        classification=classification,
        description=description,
    )


router.include_router(entity_router)


@router.get("/platform/files/{attachment_id}", summary="Download an attachment")
@requires("platform.attachment.read")
def download_file(
    attachment_id: uuid.UUID,
    expires: int | None = None,
    signature: str | None = None,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Response:
    if signature is not None and (expires is None or not files.verify_signature(attachment_id, expires, signature)):
        raise ValidationError("The signed URL is invalid or expired.")
    data, attachment = files.download_attachment(session, attachment_id)
    return Response(
        content=data,
        media_type=attachment.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{attachment.file_name}"'},
    )


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
@router.get("/search", summary="Search across entities and documents")
@requires("platform.search")
def search_endpoint(
    q: str = Query(..., min_length=1, max_length=256),
    types: str | None = Query(None, description="Comma-separated entity types."),
    limit: int = Query(20, ge=1, le=100),
    site_id: uuid.UUID | None = None,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    type_list = [item.strip() for item in types.split(",") if item.strip()] if types else None
    results = search.search(session, q, types=type_list, limit=limit, site_id=site_id)
    return {"query": q, "count": len(results), "results": results}


@router.post("/platform/search/reindex", summary="Rebuild the search index from a registered source")
@requires("platform.search.reindex")
def reindex(
    entity_type: str,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    exporter = exporters.get(entity_type)
    if exporter is None:
        raise NotFoundError("exporter", entity_type)
    indexed = 0
    for row in exporter(session, {}):
        search.index_entity(session, entity_type=entity_type, **row)
        indexed += 1
    audit.record(
        session,
        action="platform.search.reindexed",
        entity_type=entity_type,
        entity_id=entity_type,
        after={"rows": indexed},
    )
    return {"entity_type": entity_type, "indexed": indexed}


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------
@router.get("/platform/webhooks/{webhook_id}/deliveries", summary="Delivery log of a webhook")
@requires("platform.webhook.read")
def webhook_deliveries(
    webhook_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=500),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    webhook_service.get(session, webhook_id)
    rows = session.scalars(
        select(WebhookDelivery)
        .where(WebhookDelivery.webhook_id == webhook_id)
        .order_by(WebhookDelivery.created_at.desc())
        .limit(limit)
    )
    return [
        {
            "id": str(row.id),
            "event_type": row.event_type,
            "status": row.status,
            "attempts": row.attempts,
            "response_status": row.response_status,
            "last_error": row.last_error,
            "delivered_at": row.delivered_at.isoformat() if row.delivered_at else None,
        }
        for row in rows
    ]


class ReplayRequest(BaseModel):
    delivery_ids: list[uuid.UUID]


@router.post("/platform/webhooks/deliveries/replay", summary="Replay dead-lettered deliveries")
@requires("platform.webhook.update")
def replay_deliveries(
    payload: ReplayRequest,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"replayed": webhooks.replay(session, payload.delivery_ids)}


# ---------------------------------------------------------------------------
# Bulk import / export
# ---------------------------------------------------------------------------
class ImportRequest(BaseModel):
    entity_type: str
    content: str = Field(min_length=1)
    file_format: str = "CSV"
    mode: str = "DRY_RUN"
    mapping: dict[str, str] | None = None
    file_name: str | None = None


@router.post("/platform/imports", summary="Validate or apply a bulk import")
@requires("platform.import.create")
def run_import_endpoint(
    payload: ImportRequest,
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    import hashlib

    importer = importers.get(payload.entity_type)
    if importer is None:
        raise NotFoundError("importer", payload.entity_type)
    if payload.file_format.upper() == "JSON":
        rows = bulk.parse_json(payload.content)
    elif payload.file_format.upper() == "CSV":
        rows = bulk.parse_csv(payload.content)
    else:
        raise ValidationError("file_format must be CSV or JSON.")
    job = bulk.run_import(
        session,
        entity_type=payload.entity_type,
        rows=rows,
        importer=importer,
        mode=payload.mode.upper(),
        mapping=payload.mapping,
        file_name=payload.file_name,
        content_hash=hashlib.sha256(payload.content.encode()).hexdigest(),
    )
    return {
        "id": str(job.id),
        "status": job.status,
        "mode": job.mode,
        "total_rows": job.total_rows,
        "valid_rows": job.valid_rows,
        "error_count": job.error_count,
        "errors": job.errors,
        "summary": job.summary,
    }


@router.get("/platform/exports/{entity_type}", summary="Export records (classification enforced)")
@requires("platform.export.create")
def export_endpoint(
    entity_type: str,
    file_format: str = "CSV",
    columns: str | None = Query(None, description="Comma-separated columns; default all."),
    _principal: ctx.Principal = Depends(get_principal),
    session: Session = Depends(get_db),
) -> Response:
    exporter = exporters.get(entity_type)
    if exporter is None:
        raise NotFoundError("exporter", entity_type)
    rows = bulk.filter_by_classification(exporter(session, {}))
    selected = [item.strip() for item in columns.split(",") if item.strip()] if columns else None
    if file_format.upper() == "JSON":
        body = bulk.export_json(rows, selected)
        media = "application/json"
    else:
        if not rows and not selected:
            raise ValidationError("columns are required when exporting an empty set.")
        body = bulk.export_csv(rows, selected or list(rows[0].keys()))
        media = "text/csv"
    audit.record(
        session,
        action="platform.export.created",
        entity_type=entity_type,
        entity_id=entity_type,
        after={"rows": len(rows), "format": file_format},
    )
    return Response(
        content=body,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{entity_type}.{file_format.lower()}"'},
    )
