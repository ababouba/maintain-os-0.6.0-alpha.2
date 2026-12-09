"""Deterministic authorization policy: RBAC + ABAC + SoD + approval rules.

Everything here is code, never model output (CON-002).  ``authorize`` is the
single entry point used by the HTTP layer and the tool gateway.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform.authz.models import ApprovalRule, SoDPolicy
from cmms.platform.authz.permissions import grants
from cmms.platform.authz.roles import ROLE_CATALOG
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ForbiddenError

__all__ = [
    "DEFAULT_ABAC_RULES",
    "Decision",
    "ResourceAttrs",
    "authorize",
    "check",
    "check_sod",
    "evaluate_approval_rules",
    "principal_from_roles",
]

#: Built-in attribute rules; tenants may extend them in
#: ``tenant.settings["abac"]["rules"]`` with the same shape.
DEFAULT_ABAC_RULES: tuple[dict[str, Any], ...] = (
    {
        "permission": "orders.work_order.approve",
        "when": {"criticality": ["A", "CRITICAL", "HIGH"]},
        "require_roles": ["maintenance_manager", "platform_admin"],
    },
    {
        "permission": "orders.work_order.cancel",
        "when": {"criticality": ["A", "CRITICAL"]},
        "require_roles": ["maintenance_manager", "platform_admin"],
    },
    {
        "permission": "safety.permit.issue",
        "when": {},
        "require_roles": ["ehs_authority", "platform_admin"],
    },
    {
        "permission": "safety.isolation.verify",
        "when": {},
        "require_roles": ["ehs_authority", "platform_admin"],
    },
    {
        "permission": "agents.autonomy.update",
        "when": {},
        "require_step_up": True,
    },
    {
        "permission": "agents.kill_switch.activate",
        "when": {},
        "require_step_up": True,
    },
    {
        "permission": "finance.posting.approve",
        "when": {"min_amount": 10000},
        "require_step_up": True,
    },
)


@dataclass(frozen=True, slots=True)
class ResourceAttrs:
    """Attributes of the object being acted upon (ABAC input)."""

    site_id: uuid.UUID | None = None
    asset_class: str | None = None
    criticality: str | None = None
    work_type: str | None = None
    classification: str | None = None
    risk_level: str | None = None
    amount: Decimal | None = None
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def get(self, name: str) -> Any:
        value = getattr(self, name, None)
        if value is None:
            return self.attributes.get(name)
        return value


@dataclass(frozen=True, slots=True)
class Decision:
    allowed: bool
    reason: str = ""
    rule: str | None = None

    def raise_for_status(self) -> None:
        if not self.allowed:
            raise ForbiddenError(
                self.reason or "Access denied by policy.", context={"rule": self.rule} if self.rule else None
            )


def _matches_condition(rule_when: Mapping[str, Any], resource: ResourceAttrs | None) -> bool:
    if not rule_when:
        return True
    if resource is None:
        return False
    for key, expected in rule_when.items():
        actual = resource.get(key)
        if key == "min_amount":
            if actual is None or Decimal(str(actual)) < Decimal(str(expected)):
                return False
        elif key == "max_amount":
            if actual is None or Decimal(str(actual)) > Decimal(str(expected)):
                return False
        elif key == "site_ids":
            if resource.site_id is None or str(resource.site_id) not in {str(v) for v in expected}:
                return False
        elif isinstance(expected, list):
            if actual is None or str(actual) not in {str(v) for v in expected}:
                return False
        elif str(actual) != str(expected):
            return False
    return True


def check(
    principal: ctx.Principal,
    permission: str,
    resource: ResourceAttrs | None = None,
    *,
    abac_rules: tuple[Mapping[str, Any], ...] | list[Mapping[str, Any]] = DEFAULT_ABAC_RULES,
) -> Decision:
    """Evaluate RBAC then ABAC.  Deny by default (CON-011)."""
    if principal.kind == "system":
        return Decision(True, "system principal")
    tenant_id = ctx.current_tenant_id()
    if principal.tenant_id is not None and tenant_id is not None and principal.tenant_id != tenant_id:
        return Decision(False, "Principal belongs to a different tenant.", "tenant")
    patterns = principal.permissions
    if not grants(patterns, permission):
        return Decision(False, f"Missing permission '{permission}'.", "rbac")
    if (
        resource is not None
        and resource.site_id is not None
        and principal.site_ids
        and resource.site_id not in principal.site_ids
    ):
        return Decision(False, "Resource is outside the principal's site scope.", "site_scope")
    for rule in abac_rules:
        if not grants([str(rule.get("permission", ""))], permission):
            continue
        if not _matches_condition(rule.get("when", {}), resource):
            continue
        required_roles = set(rule.get("require_roles", []))
        if required_roles and not (principal.roles & required_roles):
            return Decision(
                False,
                f"Permission '{permission}' requires one of the roles {sorted(required_roles)} for this resource.",
                "abac_role",
            )
        if rule.get("require_step_up") and not principal.step_up:
            return Decision(False, f"Permission '{permission}' requires step-up authentication.", "step_up")
    return Decision(True, "allowed")


def authorize(principal: ctx.Principal, permission: str, resource: ResourceAttrs | None = None) -> None:
    """Raise :class:`ForbiddenError` unless the action is allowed."""
    check(principal, permission, resource).raise_for_status()


def check_sod(session: Session, action: str, principal: ctx.Principal, entity: Any) -> Decision:
    """Enforce segregation of duties for ``action`` on ``entity``."""
    if principal.kind == "system":
        return Decision(True, "system principal")
    policy = session.execute(
        select(SoDPolicy).where(SoDPolicy.action == action, SoDPolicy.enabled.is_(True))
    ).scalar_one_or_none()
    if policy is None:
        return Decision(True, "no SoD policy")
    actor = str(principal.id)
    for field_name in policy.conflicting_fields:
        value = entity.get(field_name) if isinstance(entity, Mapping) else getattr(entity, field_name, None)
        if value is None or str(value) != actor:
            continue
        if principal.roles & set(policy.override_roles):
            reason = ctx.current_context().reason
            if policy.require_reason_to_override and not reason:
                return Decision(False, f"SoD override for '{action}' requires a reason.", "sod_override")
            return Decision(True, "SoD override", "sod_override")
        return Decision(
            False,
            f"Segregation of duties: the actor of '{action}' must differ from '{field_name}'.",
            "sod",
        )
    return Decision(True, "SoD satisfied")


def evaluate_approval_rules(
    session: Session, object_type: str, attrs: Mapping[str, Any] | None = None
) -> list[ApprovalRule]:
    """Return the active approval rules that match ``attrs`` (ordered)."""
    resource = ResourceAttrs(
        **{k: v for k, v in (attrs or {}).items() if k in ResourceAttrs.__slots__ and k != "attributes"}
    )
    rules = session.scalars(
        select(ApprovalRule)
        .where(ApprovalRule.object_type == object_type, ApprovalRule.is_active.is_(True))
        .order_by(ApprovalRule.priority.asc(), ApprovalRule.id.asc())
    ).all()
    return [rule for rule in rules if _matches_condition(rule.conditions or {}, resource)]


def principal_from_roles(
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    role_codes: list[str],
    *,
    site_ids: frozenset[uuid.UUID] = frozenset(),
    name: str = "",
    email: str = "",
    locale: str = "en",
    timezone: str = "UTC",
    step_up: bool = False,
) -> ctx.Principal:
    """Build a principal from role codes using the system role catalog."""
    permissions: set[str] = set()
    for code in role_codes:
        definition = ROLE_CATALOG.get(code)
        if definition is not None:
            permissions.update(definition.permissions)
    return ctx.Principal(
        id=user_id,
        kind="user",
        tenant_id=tenant_id,
        roles=frozenset(role_codes),
        permissions=frozenset(permissions),
        site_ids=site_ids,
        name=name,
        email=email,
        locale=locale,
        timezone=timezone,
        step_up=step_up,
    )
