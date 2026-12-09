"""Settings registry and scoped configuration (REQ-PLT-113, REQ-ADM-001/002).

The registry is generated from ``docs/domain/D24-settings-catalog.md`` (see
``tools/gen_settings_catalog.py``).  Values are stored per scope and resolved
by specificity: user > role > asset class > site > tenant > platform default.
Sensitive settings require step-up authentication and are audited with diffs.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ForbiddenError, NotFoundError, ValidationError
from cmms.platform.services.models import Setting, SettingScope

__all__ = [
    "SENSITIVE_PREFIXES",
    "SettingDefinition",
    "catalog",
    "effective_settings",
    "get_setting",
    "is_sensitive",
    "set_setting",
]

#: Settings whose change requires step-up authentication and an explicit reason.
SENSITIVE_PREFIXES = (
    "SET-AGT-",
    "SET-SEC-",
    "SET-SAF-002",
    "SET-DGM-001",
    "SET-ERP-002",
    "SET-ERP-003",
    "SET-COL-002",
    "SET-CMN-009",
)

_SCOPE_PRIORITY = {
    SettingScope.USER: 5,
    SettingScope.ROLE: 4,
    SettingScope.ASSET_CLASS: 3,
    SettingScope.SITE: 2,
    SettingScope.TENANT: 1,
    SettingScope.PLATFORM: 0,
}


@dataclass(frozen=True, slots=True)
class SettingDefinition:
    id: str
    area: str
    label: str
    scopes: tuple[str, ...]
    default: str
    note: str


def _catalog_path() -> Path:
    override = os.environ.get("CMMS_SETTINGS_CATALOG")
    if override:
        return Path(override)
    here = Path(__file__).resolve()
    candidates = [
        here.parents[4] / "contracts" / "settings" / "catalog.yaml",  # repository checkout
        here.parents[2] / "admin" / "data" / "settings_catalog.yaml",  # packaged copy
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("settings catalog not found; run tools/gen_settings_catalog.py")


@lru_cache(maxsize=1)
def catalog() -> dict[str, SettingDefinition]:
    """Load the settings registry."""
    data = yaml.safe_load(_catalog_path().read_text(encoding="utf-8")) or {}
    definitions: dict[str, SettingDefinition] = {}
    for item in data.get("settings", []):
        definitions[item["id"]] = SettingDefinition(
            id=item["id"],
            area=item.get("area", ""),
            label=item.get("label", ""),
            scopes=tuple(item.get("scopes", [])),
            default=item.get("default", ""),
            note=item.get("note", ""),
        )
    return definitions


def is_sensitive(key: str) -> bool:
    return any(key.startswith(prefix) for prefix in SENSITIVE_PREFIXES)


def _unwrap(row: Setting) -> Any:
    value = row.value or {}
    return value.get("v", value)


def get_setting(
    session: Session,
    key: str,
    *,
    site_id: Any = None,
    user_id: Any = None,
    role_id: Any = None,
    asset_class_id: Any = None,
    default: Any = None,
) -> Any:
    """Resolve one setting by scope specificity."""
    definition = catalog().get(key)
    if definition is None:
        raise NotFoundError("setting", key)
    stmt = select(Setting).where(Setting.key == key, Setting.is_active.is_(True))
    rows = list(session.scalars(stmt))
    scope_ids = {
        SettingScope.USER: user_id,
        SettingScope.ROLE: role_id,
        SettingScope.ASSET_CLASS: asset_class_id,
        SettingScope.SITE: site_id,
        SettingScope.TENANT: ctx.require_tenant_id(),
        SettingScope.PLATFORM: None,
    }
    best: Setting | None = None
    best_rank = -1
    for row in rows:
        expected = scope_ids.get(row.scope_type)
        if row.scope_type != SettingScope.PLATFORM and (expected is None or str(row.scope_id) != str(expected)):
            continue
        rank = _SCOPE_PRIORITY[row.scope_type]
        if rank > best_rank:
            best, best_rank = row, rank
    if best is not None:
        return _unwrap(best)
    if default is not None:
        return default
    return definition.default or None


def set_setting(
    session: Session,
    key: str,
    value: Any,
    *,
    scope_type: SettingScope = SettingScope.TENANT,
    scope_id: Any = None,
    reason: str | None = None,
) -> Setting:
    """Create or update one scoped setting value (audited with a diff)."""
    definition = catalog().get(key)
    if definition is None:
        raise NotFoundError("setting", key)
    allowed_codes = {code.upper() for code in definition.scopes}
    if allowed_codes and scope_type.value not in allowed_codes and "AGENT" not in allowed_codes:
        raise ValidationError(
            f"{key} cannot be set at scope {scope_type.value}; allowed: {', '.join(sorted(allowed_codes))}.",
            errors=[{"field": "scope_type", "code": "not_allowed"}],
        )
    principal = ctx.current_context().principal
    if is_sensitive(key):
        if principal is not None and principal.kind != "system" and not principal.step_up:
            raise ForbiddenError(f"{key} is a sensitive setting and requires step-up authentication.")
        if not reason:
            raise ValidationError(
                f"{key} is a sensitive setting and requires a reason.", errors=[{"field": "reason", "code": "required"}]
            )
    if scope_type == SettingScope.TENANT:
        scope_id = scope_id or ctx.require_tenant_id()
    stmt = select(Setting).where(
        Setting.key == key,
        Setting.scope_type == scope_type,
        Setting.scope_id == (scope_id if scope_id is not None else None),
    )
    row = session.execute(stmt).scalar_one_or_none()
    before = None
    if row is None:
        row = Setting(key=key, scope_type=scope_type, scope_id=scope_id, value={"v": value}, change_reason=reason)
        session.add(row)
    else:
        before = {"value": _unwrap(row), "is_active": row.is_active}
        row.value = {"v": value}
        row.is_active = True
        row.change_reason = reason
    row.updated_by = principal.id if principal else None
    session.flush()
    audit.record(
        session,
        action="platform.setting.changed",
        entity_type="setting",
        entity_id=row.id,
        before=before,
        after={
            "key": key,
            "scope_type": scope_type.value,
            "scope_id": str(scope_id) if scope_id else None,
            "value": value,
        },
        reason=reason,
    )
    return row


def effective_settings(
    session: Session, *, site_id: Any = None, tenant_settings: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Merge platform defaults, tenant settings and site overrides."""
    resolved: dict[str, Any] = {key: definition.default for key, definition in catalog().items()}
    for key, value in (tenant_settings or {}).items():
        resolved[key] = value
    rows = list(session.scalars(select(Setting).where(Setting.is_active.is_(True))))
    for scope in (SettingScope.TENANT, SettingScope.SITE):
        for row in rows:
            if row.scope_type != scope:
                continue
            if scope == SettingScope.SITE and (site_id is None or str(row.scope_id) != str(site_id)):
                continue
            resolved[row.key] = _unwrap(row)
    return resolved
