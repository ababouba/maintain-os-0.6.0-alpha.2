"""HTTP platform: middleware, authentication, problem details, idempotency."""

from cmms.platform.http.deps import (
    PermissionRoute,
    get_db,
    get_principal,
    require,
    require_any,
    requires,
)
from cmms.platform.http.problem import register_exception_handlers

__all__ = [
    "PermissionRoute",
    "get_db",
    "get_principal",
    "register_exception_handlers",
    "require",
    "require_any",
    "requires",
]
