"""Transactional outbox (ADR-0009, REQ-PLT-015).

Producers call :func:`publish` inside their business transaction.  The relay
(``outbox.relay`` job) claims unpublished rows, dispatches them on the
in-process bus and marks them published.  Delivery is at-least-once; rows that
exceed the retry budget move to the dead-letter state for replay tooling.
"""

from cmms.platform.outbox.models import OutboxEvent
from cmms.platform.outbox.service import publish, relay

__all__ = ["OutboxEvent", "publish", "relay"]
