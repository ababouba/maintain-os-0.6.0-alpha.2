"""Authorization: RBAC role catalog, ABAC policy, SoD and approval rules."""

from cmms.platform.authz.permissions import (
    PERMISSION_ACTIONS,
    expand_permissions,
    grants,
    permission_matches,
)
from cmms.platform.authz.policy import (
    ResourceAttrs,
    authorize,
    check_sod,
    evaluate_approval_rules,
)
from cmms.platform.authz.roles import ROLE_CATALOG, RoleDefinition, role_definitions

__all__ = [
    "PERMISSION_ACTIONS",
    "ROLE_CATALOG",
    "ResourceAttrs",
    "RoleDefinition",
    "authorize",
    "check_sod",
    "evaluate_approval_rules",
    "expand_permissions",
    "grants",
    "permission_matches",
    "role_definitions",
]
