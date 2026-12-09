"""Code sets, number sequences, feature flags, custom fields and calendars."""

from __future__ import annotations

import re
import uuid
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import NotFoundError, ValidationError
from cmms.platform.kernel.time import utcnow
from cmms.platform.services.models import (
    Calendar,
    CodeMapping,
    CodeSet,
    CodeValue,
    CustomFieldDefinition,
    FeatureFlag,
    NumberSequence,
    SettingScope,
)

__all__ = [
    "add_code_value",
    "add_working_days",
    "ensure_code_set",
    "is_enabled",
    "is_working_day",
    "list_code_values",
    "next_number",
    "set_flag",
    "validate_custom_fields",
    "working_days",
]


# ---------------------------------------------------------------------------
# Number sequences (REQ-PLT-120)
# ---------------------------------------------------------------------------
def next_number(
    session: Session,
    entity_type: str,
    *,
    site_id: uuid.UUID | None = None,
    prefix: str | None = None,
    year: int | None = None,
) -> str:
    """Return the next human-readable number for ``entity_type``.

    The sequence row is locked (``SELECT ... FOR UPDATE``) so two concurrent
    requests can never receive the same number.
    """
    resolved_year = year if year is not None else utcnow().year
    stmt = (
        select(NumberSequence)
        .where(
            NumberSequence.entity_type == entity_type,
            NumberSequence.site_id == (site_id if site_id is not None else None),
            NumberSequence.year == resolved_year,
            NumberSequence.is_active.is_(True),
        )
        .with_for_update()
    )
    sequence = session.execute(stmt).scalar_one_or_none()
    if sequence is None:
        sequence = NumberSequence(
            entity_type=entity_type,
            site_id=site_id,
            year=resolved_year,
            prefix=prefix if prefix is not None else entity_type[:3].upper() + "-",
            next_value=1,
            padding=5,
        )
        session.add(sequence)
        session.flush()
        # Re-read under a row lock so a concurrent creator cannot hand out the same value.
        sequence = session.execute(
            select(NumberSequence).where(NumberSequence.id == sequence.id).with_for_update()
        ).scalar_one()
    value = sequence.next_value
    sequence.next_value = value + 1
    if prefix is not None:
        sequence.prefix = prefix
    session.flush()
    return f"{sequence.prefix}{resolved_year}-{value:0{sequence.padding}d}"


# ---------------------------------------------------------------------------
# Code sets (REQ-PLT-112)
# ---------------------------------------------------------------------------
def ensure_code_set(
    session: Session,
    code: str,
    name: str,
    *,
    description: str | None = None,
    is_system: bool = False,
) -> CodeSet:
    code_set = session.execute(select(CodeSet).where(CodeSet.code == code)).scalar_one_or_none()
    if code_set is None:
        code_set = CodeSet(code=code, name=name, description=description, is_system=is_system)
        session.add(code_set)
        session.flush()
    return code_set


def add_code_value(
    session: Session,
    code_set: CodeSet | str,
    code: str,
    labels: dict[str, str],
    *,
    description: str | None = None,
    sort_order: int = 0,
    attributes: dict[str, Any] | None = None,
) -> CodeValue:
    resolved = code_set
    if isinstance(code_set, str):
        resolved = session.execute(select(CodeSet).where(CodeSet.code == code_set)).scalar_one_or_none()
        if resolved is None:
            raise NotFoundError("code_set", code_set)
    existing = session.execute(
        select(CodeValue).where(CodeValue.code_set_id == resolved.id, CodeValue.code == code)
    ).scalar_one_or_none()
    if existing is not None:
        existing.labels = {**(existing.labels or {}), **labels}
        existing.description = description or existing.description
        existing.sort_order = sort_order
        existing.attributes = {**(existing.attributes or {}), **(attributes or {})}
        session.flush()
        return existing
    value = CodeValue(
        code_set_id=resolved.id,
        code=code,
        labels=labels,
        description=description,
        sort_order=sort_order,
        attributes=attributes or {},
    )
    session.add(value)
    session.flush()
    return value


def list_code_values(
    session: Session, code_set_code: str, *, locale: str = "en", include_inactive: bool = False
) -> list[dict[str, Any]]:
    code_set = session.execute(select(CodeSet).where(CodeSet.code == code_set_code)).scalar_one_or_none()
    if code_set is None:
        return []
    stmt = select(CodeValue).where(CodeValue.code_set_id == code_set.id).order_by(CodeValue.sort_order, CodeValue.code)
    if not include_inactive:
        stmt = stmt.where(CodeValue.is_active.is_(True))
    result: list[dict[str, Any]] = []
    for value in session.scalars(stmt):
        labels = value.labels or {}
        result.append(
            {
                "id": str(value.id),
                "code": value.code,
                "label": labels.get(locale) or labels.get("en") or value.code,
                "labels": labels,
                "description": value.description,
                "attributes": value.attributes,
            }
        )
    return result


def map_external_code(
    session: Session, code_value: CodeValue, external_system: str, external_code: str, external_name: str | None = None
) -> CodeMapping:
    mapping = session.execute(
        select(CodeMapping).where(
            CodeMapping.code_value_id == code_value.id, CodeMapping.external_system == external_system
        )
    ).scalar_one_or_none()
    if mapping is None:
        mapping = CodeMapping(
            code_value_id=code_value.id,
            external_system=external_system,
            external_code=external_code,
            external_name=external_name,
        )
        session.add(mapping)
    else:
        mapping.external_code = external_code
        mapping.external_name = external_name
    session.flush()
    return mapping


# ---------------------------------------------------------------------------
# Feature flags and kill switches (REQ-PLT-114)
# ---------------------------------------------------------------------------
def is_enabled(
    session: Session, key: str, *, site_id: uuid.UUID | None = None, user_id: uuid.UUID | None = None
) -> bool:
    """Resolve a flag: user > site > tenant > default."""
    rows = list(session.scalars(select(FeatureFlag).where(FeatureFlag.key == key)))
    if not rows:
        return False
    best_rank = -1
    value = False
    for row in rows:
        if row.scope_type == SettingScope.USER and (user_id is None or str(row.scope_id) != str(user_id)):
            continue
        if row.scope_type == SettingScope.SITE and (site_id is None or str(row.scope_id) != str(site_id)):
            continue
        rank = {SettingScope.USER: 3, SettingScope.SITE: 2, SettingScope.TENANT: 1, SettingScope.PLATFORM: 0}.get(
            row.scope_type, 0
        )
        if rank > best_rank:
            best_rank, value = rank, row.enabled
    return value


def set_flag(
    session: Session,
    key: str,
    enabled: bool,
    *,
    scope_type: SettingScope = SettingScope.TENANT,
    scope_id: uuid.UUID | None = None,
    description: str | None = None,
    is_kill_switch: bool = False,
    reason: str | None = None,
) -> FeatureFlag:
    if scope_type == SettingScope.TENANT and scope_id is None:
        scope_id = ctx.require_tenant_id()
    row = session.execute(
        select(FeatureFlag).where(
            FeatureFlag.key == key, FeatureFlag.scope_type == scope_type, FeatureFlag.scope_id == scope_id
        )
    ).scalar_one_or_none()
    before = None
    if row is None:
        row = FeatureFlag(
            key=key,
            enabled=enabled,
            scope_type=scope_type,
            scope_id=scope_id,
            description=description,
            is_kill_switch=is_kill_switch,
        )
        session.add(row)
    else:
        before = {"enabled": row.enabled}
        row.enabled = enabled
        row.description = description or row.description
        row.is_kill_switch = is_kill_switch
    session.flush()
    audit.record(
        session,
        action="platform.feature_flag.changed",
        entity_type="feature_flag",
        entity_id=row.id,
        before=before,
        after={"key": key, "enabled": enabled, "scope_type": scope_type.value, "kill_switch": is_kill_switch},
        reason=reason,
    )
    return row


# ---------------------------------------------------------------------------
# Custom fields (REQ-PLT-105)
# ---------------------------------------------------------------------------
_FIELD_TYPES = {"TEXT", "NUMBER", "DATE", "BOOLEAN", "SELECT", "MULTISELECT", "REFERENCE", "JSON"}


def validate_custom_fields(session: Session, entity_type: str, values: dict[str, Any] | None) -> dict[str, Any]:
    """Validate and normalize custom field values for ``entity_type``."""
    definitions = list(
        session.scalars(
            select(CustomFieldDefinition).where(
                CustomFieldDefinition.entity_type == entity_type,
                CustomFieldDefinition.is_active.is_(True),
            )
        )
    )
    by_key = {definition.key: definition for definition in definitions}
    provided = dict(values or {})
    unknown = set(provided) - set(by_key)
    if unknown:
        raise ValidationError(
            f"Unknown custom fields for {entity_type}: {', '.join(sorted(unknown))}.",
            errors=[{"field": key, "code": "unknown"} for key in sorted(unknown)],
        )
    result: dict[str, Any] = {}
    for key, definition in by_key.items():
        value = provided.get(key, (definition.default_value or {}).get("v") if definition.default_value else None)
        if value is None or value == "":
            if definition.required:
                raise ValidationError(f"Custom field '{key}' is required.", errors=[{"field": key, "code": "required"}])
            continue
        result[key] = _coerce_custom(definition, value)
    return result


def _coerce_custom(definition: CustomFieldDefinition, value: Any) -> Any:
    field_type = definition.field_type.upper()
    if field_type not in _FIELD_TYPES:
        raise ValidationError(f"Custom field '{definition.key}' has an unsupported type '{definition.field_type}'.")
    try:
        if field_type == "NUMBER":
            number = float(value)
            if "min" in (definition.validation or {}) and number < float(definition.validation["min"]):
                raise ValueError("below minimum")
            if "max" in (definition.validation or {}) and number > float(definition.validation["max"]):
                raise ValueError("above maximum")
            return number
        if field_type == "BOOLEAN":
            if isinstance(value, bool):
                return value
            return str(value).strip().lower() in {"1", "true", "yes", "on"}
        if field_type == "DATE":
            return date.fromisoformat(str(value)).isoformat()
        if field_type in {"SELECT", "MULTISELECT"}:
            options = {str(option) for option in (definition.options or [])}
            selected = [str(item) for item in value] if field_type == "MULTISELECT" else [str(value)]
            invalid = [item for item in selected if options and item not in options]
            if invalid:
                raise ValueError(f"not in options: {invalid}")
            return selected if field_type == "MULTISELECT" else selected[0]
        if field_type == "REFERENCE":
            return str(uuid.UUID(str(value)))
        if field_type == "JSON":
            if not isinstance(value, dict | list):
                raise ValueError("must be an object or array")
            return value
        text = str(value)
        pattern = (definition.validation or {}).get("pattern")
        if pattern and not re.fullmatch(pattern, text):
            raise ValueError("does not match pattern")
        max_length = (definition.validation or {}).get("max_length")
        if max_length and len(text) > int(max_length):
            raise ValueError("too long")
        return text
    except ValueError as exc:
        raise ValidationError(
            f"Custom field '{definition.key}' is invalid: {exc}.",
            errors=[{"field": definition.key, "code": "invalid", "message": str(exc)}],
        ) from exc


# ---------------------------------------------------------------------------
# Calendars (REQ-PLT-110)
# ---------------------------------------------------------------------------
def _holidays(calendar: Calendar) -> set[date]:
    result: set[date] = set()
    for item in calendar.holidays or []:
        try:
            result.add(date.fromisoformat(str(item["date"])))
        except (KeyError, TypeError, ValueError):
            continue
    return result


def is_working_day(calendar: Calendar, day: date) -> bool:
    if calendar.effective_from and day < calendar.effective_from:
        return False
    if calendar.effective_to and day > calendar.effective_to:
        return False
    return day.weekday() in set(calendar.workdays or []) and day not in _holidays(calendar)


def working_days(calendar: Calendar, start: date, end: date) -> list[date]:
    days: list[date] = []
    current = start
    while current <= end:
        if is_working_day(calendar, current):
            days.append(current)
        current += timedelta(days=1)
    return days


def add_working_days(calendar: Calendar, start: date, count: int) -> date:
    """Return the date ``count`` working days after ``start`` (negative = before)."""
    step = 1 if count >= 0 else -1
    remaining = abs(count)
    current = start
    while remaining > 0:
        current += timedelta(days=step)
        if is_working_day(calendar, current):
            remaining -= 1
    return current
