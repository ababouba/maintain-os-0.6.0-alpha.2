"""Permission matching.

A permission is a dotted string ``<module>.<resource>.<action>``.  Roles grant
*patterns*; ``*`` matches any suffix (including dots), so ``assets.*`` covers
every resource and action of the assets module and ``*.read`` covers read
access everywhere.  Only the platform administrator role may hold ``*``.
"""

from __future__ import annotations

from collections.abc import Iterable
from fnmatch import fnmatchcase

__all__ = ["PERMISSION_ACTIONS", "expand_permissions", "grants", "permission_matches", "validate_permission"]

#: Action verbs used across modules (documentation and UI grouping).
PERMISSION_ACTIONS = (
    "read",
    "create",
    "update",
    "delete",
    "submit",
    "approve",
    "reject",
    "plan",
    "schedule",
    "assign",
    "start",
    "hold",
    "complete",
    "close",
    "cancel",
    "reopen",
    "issue",
    "return",
    "reserve",
    "adjust",
    "transfer",
    "count",
    "activate",
    "deactivate",
    "execute",
    "decide",
    "revoke",
    "verify",
    "export",
    "import",
    "run",
    "promote",
    "rollback",
    "post",
    "ingest",
    "mirror",
)


def permission_matches(granted: str, required: str) -> bool:
    """Return True when the granted pattern covers the required permission."""
    if granted == "*":
        return True
    return fnmatchcase(required, granted)


def grants(granted: Iterable[str], required: str) -> bool:
    """Return True when any granted pattern covers ``required``."""
    return any(permission_matches(pattern, required) for pattern in granted)


def expand_permissions(patterns: Iterable[str], catalog: Iterable[str]) -> set[str]:
    """Return the concrete permissions from ``catalog`` covered by ``patterns``."""
    return {permission for permission in catalog if grants(patterns, permission)}


def validate_permission(permission: str) -> str:
    """Validate the shape of a concrete permission string."""
    parts = permission.split(".")
    if len(parts) < 3 or any(not part or part == "*" for part in parts):
        raise ValueError(f"invalid permission: {permission!r} (expected module.resource.action)")
    return permission
