"""Generic CRUD service shared by every module.

The service is the *only* place that writes audit entries and outbox events
for record-level changes, so every module gets attribution (CON-020) and
event publication (REQ-PLT-015) by construction.  Domain-specific rules live
in module services, which call these methods or register hooks.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import Uuid, func, select, tuple_
from sqlalchemy.exc import IntegrityError, StaleDataError
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import (
    ConflictError,
    NotFoundError,
    PreconditionFailedError,
    ValidationError,
)
from cmms.platform.kernel.schemas import (
    Page,
    SchemaSet,
    coerce_sort_value,
    decode_cursor,
    encode_cursor,
    snapshot,
)
from cmms.platform.kernel.time import utcnow
from cmms.platform.outbox import publish as publish_event

__all__ = ["CrudConfig", "CrudHooks", "CrudService"]


@dataclass(frozen=True)
class CrudHooks:
    """Optional domain hooks around the generic lifecycle."""

    before_create: Callable[[Session, dict[str, Any]], dict[str, Any]] | None = None
    after_create: Callable[[Session, Any], None] | None = None
    before_update: Callable[[Session, Any, dict[str, Any]], dict[str, Any]] | None = None
    after_update: Callable[[Session, Any], None] | None = None
    before_delete: Callable[[Session, Any], None] | None = None
    after_delete: Callable[[Session, Any], None] | None = None


@dataclass(frozen=True)
class CrudConfig:
    """Everything the generic service and router need to know about a resource."""

    model: type[Any]
    schemas: SchemaSet
    prefix: str
    tag: str
    permission: str
    search_fields: tuple[str, ...] = ()
    filter_fields: tuple[str, ...] = ()
    order_fields: tuple[str, ...] = ()
    default_order: str = "-created_at"
    event_prefix: str | None = None
    entity_type: str | None = None
    audit: bool = True
    events: bool = True
    soft_delete: bool = False
    allow_create: bool = True
    allow_update: bool = True
    allow_delete: bool = True
    include_deleted_in_list: bool = False
    hooks: CrudHooks = field(default_factory=CrudHooks)

    @property
    def events_prefix(self) -> str:
        return self.event_prefix or self.permission

    @property
    def entity(self) -> str:
        return self.entity_type or self.model.__name__.lower()


def _coerce_filter(column: Any, value: Any) -> Any:
    if value is None:
        return None
    col_type = column.type
    if isinstance(col_type, Uuid):
        try:
            return uuid.UUID(str(value))
        except ValueError as exc:
            raise ValidationError(
                f"Invalid identifier for filter '{column.key}'.", errors=[{"field": column.key, "code": "invalid"}]
            ) from exc
    enum_cls = getattr(col_type, "enum_class", None)
    if enum_cls is not None:
        try:
            return enum_cls(value)
        except ValueError as exc:
            allowed = ", ".join(member.value for member in enum_cls)
            raise ValidationError(
                f"Invalid value for filter '{column.key}'. Allowed: {allowed}.",
                errors=[{"field": column.key, "code": "invalid_enum"}],
            ) from exc
    if (
        isinstance(value, str)
        and isinstance(getattr(col_type, "python_type", None), type)
        and col_type.python_type is bool
    ):
        return value.lower() in {"1", "true", "yes"}
    return value


class CrudService:
    """Record-level operations for one resource."""

    def __init__(self, config: CrudConfig) -> None:
        self.config = config
        self.model = config.model
        mapper = self.model.__mapper__
        self.columns = {column.key: column for prop in mapper.column_attrs for column in prop.columns}

    # ------------------------------------------------------------------ read
    def _base_select(self, *, include_deleted: bool = False) -> Any:
        stmt = select(self.model)
        if self.config.soft_delete and not include_deleted and hasattr(self.model, "deleted_at"):
            stmt = stmt.where(self.model.deleted_at.is_(None))
        return stmt

    def list(
        self,
        session: Session,
        *,
        filters: Mapping[str, Any] | None = None,
        q: str | None = None,
        limit: int = 50,
        cursor: str | None = None,
        order: str | None = None,
        include_total: bool = False,
        include_deleted: bool = False,
    ) -> Page[Any]:
        """Keyset-paginated list with exact filters and a quick search."""
        cfg = self.config
        stmt = self._base_select(include_deleted=include_deleted or cfg.include_deleted_in_list)
        conditions: list[Any] = []
        for key, raw in (filters or {}).items():
            if raw is None or key not in cfg.filter_fields or key not in self.columns:
                continue
            value = _coerce_filter(self.columns[key], raw)
            if value is None:
                continue
            condition = self.columns[key] == value
            conditions.append(condition)
            stmt = stmt.where(condition)
        if q:
            term = q.strip()
            if term:
                search_columns = [self.columns[name] for name in cfg.search_fields if name in self.columns]
                if search_columns:
                    from cmms.platform.kernel.db import ilike_any

                    condition = ilike_any(search_columns, term)
                    conditions.append(condition)
                    stmt = stmt.where(condition)

        order_by = (order or cfg.default_order).strip()
        descending = order_by.startswith("-")
        order_field = order_by.lstrip("-")
        allowed_order = set(cfg.order_fields) | {"id", "created_at", "updated_at"}
        if order_field not in allowed_order or order_field not in self.columns:
            raise ValidationError(
                f"Cannot order by '{order_field}'.",
                errors=[{"field": "order", "code": "not_orderable"}],
            )
        order_column = self.columns[order_field]
        if cursor:
            parsed = decode_cursor(cursor)
            sort_value = coerce_sort_value(order_column, parsed.sort)
            comparison = tuple_(order_column, self.model.id)
            bound = tuple_(sort_value, parsed.id)
            stmt = stmt.where(comparison < bound if descending else comparison > bound)
        stmt = stmt.order_by(
            order_column.desc() if descending else order_column.asc(),
            self.model.id.desc() if descending else self.model.id.asc(),
        )
        rows = list(session.scalars(stmt.limit(limit + 1)))
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = None
        if has_more and rows:
            last = rows[-1]
            next_cursor = encode_cursor(getattr(last, order_field), last.id)
        total = None
        if include_total:
            count_stmt = select(func.count()).select_from(self.model)
            for condition in conditions:
                count_stmt = count_stmt.where(condition)
            if cfg.soft_delete and hasattr(self.model, "deleted_at"):
                count_stmt = count_stmt.where(self.model.deleted_at.is_(None))
            total = int(session.scalar(count_stmt) or 0)
        return Page(items=rows, next_cursor=next_cursor, total=total)

    def get(self, session: Session, identifier: uuid.UUID, *, include_deleted: bool = False) -> Any:
        stmt = self._base_select(include_deleted=include_deleted).where(self.model.id == identifier)
        instance = session.execute(stmt).scalar_one_or_none()
        if instance is None:
            raise NotFoundError(self.config.entity, identifier)
        return instance

    def find(self, session: Session, identifier: uuid.UUID) -> Any | None:
        return session.execute(
            self._base_select(include_deleted=True).where(self.model.id == identifier)
        ).scalar_one_or_none()

    def count(self, session: Session, **filters: Any) -> int:
        stmt = select(func.count()).select_from(self.model)
        for key, value in filters.items():
            if key in self.columns and value is not None:
                stmt = stmt.where(self.columns[key] == _coerce_filter(self.columns[key], value))
        return int(session.scalar(stmt) or 0)

    # ----------------------------------------------------------------- write
    def _actor_id(self) -> uuid.UUID | None:
        principal = ctx.current_context().principal
        return principal.id if principal else None

    def create(self, session: Session, data: Mapping[str, Any]) -> Any:
        cfg = self.config
        payload = dict(data)
        if cfg.hooks.before_create is not None:
            payload = cfg.hooks.before_create(session, payload)
        instance = self.model(**payload)
        if hasattr(instance, "created_by"):
            instance.created_by = self._actor_id()
        if hasattr(instance, "updated_by"):
            instance.updated_by = self._actor_id()
        session.add(instance)
        try:
            session.flush()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(f"Could not create {cfg.entity}: a uniqueness or reference constraint failed.") from exc
        after = snapshot(instance)
        if cfg.audit:
            audit.record(
                session,
                action=f"{cfg.events_prefix}.created",
                entity_type=cfg.entity,
                entity_id=instance.id,
                after=after,
            )
        if cfg.events:
            publish_event(
                session,
                event_type=f"{cfg.events_prefix}.created",
                aggregate_type=cfg.entity,
                aggregate_id=instance.id,
                payload={"id": str(instance.id), "data": after},
            )
        if cfg.hooks.after_create is not None:
            cfg.hooks.after_create(session, instance)
        return instance

    def update(self, session: Session, instance: Any, data: Mapping[str, Any], *, reason: str | None = None) -> Any:
        cfg = self.config
        payload = dict(data)
        if cfg.hooks.before_update is not None:
            payload = cfg.hooks.before_update(session, instance, payload)
        if not payload:
            return instance
        before = snapshot(instance)
        for key, value in payload.items():
            if key not in self.columns:
                raise ValidationError(f"Unknown field '{key}' for {cfg.entity}.")
            setattr(instance, key, value)
        if hasattr(instance, "updated_by"):
            instance.updated_by = self._actor_id()
        try:
            session.flush()
        except StaleDataError as exc:
            session.rollback()
            raise PreconditionFailedError("The record was modified by someone else. Reload and retry.") from exc
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(f"Could not update {cfg.entity}: a uniqueness or reference constraint failed.") from exc
        after = snapshot(instance)
        changed = {key: after.get(key) for key in payload}
        if cfg.audit:
            audit.record(
                session,
                action=f"{cfg.events_prefix}.updated",
                entity_type=cfg.entity,
                entity_id=instance.id,
                before=before,
                after=after,
                reason=reason,
            )
        if cfg.events:
            publish_event(
                session,
                event_type=f"{cfg.events_prefix}.updated",
                aggregate_type=cfg.entity,
                aggregate_id=instance.id,
                payload={"id": str(instance.id), "changed": changed},
            )
        if cfg.hooks.after_update is not None:
            cfg.hooks.after_update(session, instance)
        return instance

    def delete(self, session: Session, instance: Any, *, reason: str | None = None) -> None:
        cfg = self.config
        if cfg.hooks.before_delete is not None:
            cfg.hooks.before_delete(session, instance)
        before = snapshot(instance)
        if cfg.soft_delete and hasattr(instance, "deleted_at"):
            instance.deleted_at = utcnow()
            instance.deleted_by = self._actor_id()
            session.flush()
        else:
            session.delete(instance)
            try:
                session.flush()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(f"Could not delete {cfg.entity}: it is referenced by other records.") from exc
        if cfg.audit:
            audit.record(
                session,
                action=f"{cfg.events_prefix}.deleted",
                entity_type=cfg.entity,
                entity_id=before.get("id", instance.id),
                before=before,
                after=None,
                reason=reason,
            )
        if cfg.events:
            publish_event(
                session,
                event_type=f"{cfg.events_prefix}.deleted",
                aggregate_type=cfg.entity,
                aggregate_id=instance.id,
                payload={"id": str(instance.id), "soft": cfg.soft_delete},
            )
        if cfg.hooks.after_delete is not None:
            cfg.hooks.after_delete(session, instance)

    # ----------------------------------------------------------------- utils
    def record_action(
        self,
        session: Session,
        instance: Any,
        action: str,
        *,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
        reason: str | None = None,
        event_payload: dict[str, Any] | None = None,
    ) -> None:
        """Record a domain action (transition, approval ...) for this entity."""
        cfg = self.config
        if cfg.audit:
            audit.record(
                session,
                action=f"{cfg.events_prefix}.{action}",
                entity_type=cfg.entity,
                entity_id=instance.id,
                before=before,
                after=after if after is not None else snapshot(instance),
                reason=reason,
            )
        if cfg.events:
            publish_event(
                session,
                event_type=f"{cfg.events_prefix}.{action}",
                aggregate_type=cfg.entity,
                aggregate_id=instance.id,
                payload=event_payload or {"id": str(instance.id), "data": snapshot(instance)},
            )


def default_order_fields(extra: Sequence[str] = ()) -> tuple[str, ...]:
    return tuple(dict.fromkeys([*extra, "created_at", "updated_at", "id"]))
