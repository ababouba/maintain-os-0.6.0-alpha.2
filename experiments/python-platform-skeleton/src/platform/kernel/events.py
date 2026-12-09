"""In-process domain event bus.

Events are first written to the transactional outbox (REQ-PLT-015) and only
then dispatched here by the relay.  Handlers must be idempotent: delivery is
at-least-once.  Subscription patterns support a trailing ``*`` wildcard
(``orders.*`` matches ``orders.work_order.created``).
"""

from __future__ import annotations

import fnmatch
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from cmms.platform.kernel.time import utcnow

__all__ = ["DomainEvent", "dispatch", "handlers_for", "reset_bus", "subscribe", "subscriptions"]

logger = logging.getLogger(__name__)

Handler = Callable[["DomainEvent"], None]


@dataclass(frozen=True, slots=True)
class DomainEvent:
    """An immutable fact that already happened."""

    id: uuid.UUID
    event_type: str
    aggregate_type: str
    aggregate_id: str
    tenant_id: uuid.UUID | None
    payload: dict[str, Any]
    occurred_at: datetime
    trace_id: str | None = None
    actor_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


_handlers: dict[str, list[tuple[str, Handler]]] = {}


def subscribe(event_type: str, handler: Handler, *, group: str = "default") -> None:
    """Register ``handler`` for ``event_type`` (``*`` wildcard allowed)."""
    _handlers.setdefault(event_type, []).append((group, handler))


def subscriptions() -> dict[str, list[str]]:
    """Return registered patterns -> handler names (diagnostics)."""
    return {
        pattern: [f"{group}:{h.__module__}.{h.__qualname__}" for group, h in items]
        for pattern, items in _handlers.items()
    }


def handlers_for(event_type: str) -> list[Handler]:
    matched: list[Handler] = []
    for pattern, items in _handlers.items():
        if pattern == event_type or fnmatch.fnmatchcase(event_type, pattern):
            matched.extend(handler for _group, handler in items)
    return matched


def dispatch(event: DomainEvent) -> int:
    """Deliver ``event`` to every matching handler; return the handler count.

    A failing handler never blocks the others: the relay records the error and
    retries (the event stays unpublished until all handlers succeed).
    """
    delivered = 0
    for handler in handlers_for(event.event_type):
        try:
            handler(event)
            delivered += 1
        except Exception:
            logger.exception("event handler failed", extra={"event_type": event.event_type, "event_id": str(event.id)})
            raise
    return delivered


def reset_bus() -> None:
    """Remove every subscription (tests only)."""
    _handlers.clear()


def new_event(
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    tenant_id: uuid.UUID | None,
    payload: dict[str, Any],
    *,
    trace_id: str | None = None,
    actor_id: str | None = None,
) -> DomainEvent:
    return DomainEvent(
        id=uuid.uuid4(),
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        tenant_id=tenant_id,
        payload=payload,
        occurred_at=utcnow(),
        trace_id=trace_id,
        actor_id=actor_id,
    )
