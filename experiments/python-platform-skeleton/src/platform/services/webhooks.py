"""Outbound webhooks: signed payloads, retries, dead-letter, replay.

REQ-PLT-116.  Event fan-out happens in the ``webhooks.dispatch`` job (triggered
by the outbox relay) and delivery in ``webhooks.deliver``.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import uuid
from datetime import timedelta
from fnmatch import fnmatchcase
from typing import Any

import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from cmms.platform.jobs.models import Job
from cmms.platform.jobs.service import JobContext, register_handler
from cmms.platform.kernel.errors import NotFoundError
from cmms.platform.kernel.events import DomainEvent
from cmms.platform.kernel.time import utcnow
from cmms.platform.services.models import Webhook, WebhookDelivery

__all__ = ["create_webhook", "deliver_pending", "dispatch_event", "sign_payload"]

logger = logging.getLogger(__name__)
_BACKOFF_SECONDS = (30, 120, 600, 3600, 10800)


def create_webhook(
    session: Session,
    *,
    name: str,
    url: str,
    secret: str,
    events: list[str],
    headers: dict[str, str] | None = None,
    description: str | None = None,
) -> Webhook:
    webhook = Webhook(name=name, url=url, secret=secret, events=events, headers=headers or {}, description=description)
    session.add(webhook)
    session.flush()
    return webhook


def sign_payload(secret: str, body: bytes, timestamp: int) -> str:
    """HMAC-SHA256 signature over ``timestamp.body`` (replay-protected)."""
    return hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def _matches(patterns: list[str], event_type: str) -> bool:
    return any(fnmatchcase(event_type, pattern) for pattern in patterns)


def dispatch_event(session: Session, event: DomainEvent) -> int:
    """Create delivery rows for every webhook subscribed to ``event``."""
    webhooks = list(session.scalars(select(Webhook).where(Webhook.is_active.is_(True))))
    created = 0
    for webhook in webhooks:
        if not _matches(webhook.events or [], event.event_type):
            continue
        session.add(
            WebhookDelivery(
                webhook_id=webhook.id,
                event_id=event.id,
                event_type=event.event_type,
                payload={
                    "id": str(event.id),
                    "type": event.event_type,
                    "aggregate_type": event.aggregate_type,
                    "aggregate_id": event.aggregate_id,
                    "occurred_at": event.occurred_at.isoformat(),
                    "trace_id": event.trace_id,
                    "data": event.payload,
                },
                status="PENDING",
            )
        )
        created += 1
    if created:
        session.flush()
    return created


def deliver_pending(session: Session, *, limit: int = 50, client: httpx.Client | None = None) -> dict[str, int]:
    """Attempt delivery of due rows.  Network I/O is injectable for tests."""
    now = utcnow()
    rows = list(
        session.scalars(
            select(WebhookDelivery)
            .where(
                WebhookDelivery.status.in_(["PENDING", "RETRYING"]),
                or_(WebhookDelivery.next_attempt_at.is_(None), WebhookDelivery.next_attempt_at <= now),
            )
            .order_by(WebhookDelivery.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    )
    stats = {"attempted": 0, "delivered": 0, "retried": 0, "dead": 0}
    owns_client = client is None
    http = client or httpx.Client(timeout=10.0)
    try:
        for delivery in rows:
            webhook = session.get(Webhook, delivery.webhook_id)
            if webhook is None or not webhook.is_active:
                delivery.status = "DEAD"
                delivery.last_error = "webhook inactive or deleted"
                stats["dead"] += 1
                continue
            stats["attempted"] += 1
            body = json.dumps(delivery.payload, separators=(",", ":"), sort_keys=True, default=str).encode()
            timestamp = int(now.timestamp())
            headers = {
                "content-type": "application/json",
                "x-cmms-event": delivery.event_type,
                "x-cmms-delivery": str(delivery.id),
                "x-cmms-timestamp": str(timestamp),
                "x-cmms-signature": f"v1={sign_payload(webhook.secret, body, timestamp)}",
                **{str(k): str(v) for k, v in (webhook.headers or {}).items()},
            }
            delivery.attempts += 1
            try:
                response = http.post(webhook.url, content=body, headers=headers)
                delivery.response_status = response.status_code
                delivery.response_body = response.text[:2000]
                if 200 <= response.status_code < 300:
                    delivery.status = "DELIVERED"
                    delivery.delivered_at = utcnow()
                    webhook.last_success_at = utcnow()
                    stats["delivered"] += 1
                else:
                    raise httpx.HTTPStatusError("non-2xx response", request=response.request, response=response)
            except Exception as exc:  # network errors and non-2xx are retried
                delivery.last_error = f"{type(exc).__name__}: {exc}"[:2000]
                webhook.last_failure_at = utcnow()
                if delivery.attempts >= webhook.max_retries:
                    delivery.status = "DEAD"
                    stats["dead"] += 1
                    logger.warning("webhook delivery dead-lettered", extra={"delivery_id": str(delivery.id)})
                else:
                    delay = _BACKOFF_SECONDS[min(delivery.attempts - 1, len(_BACKOFF_SECONDS) - 1)]
                    delivery.status = "RETRYING"
                    delivery.next_attempt_at = utcnow() + timedelta(seconds=delay)
                    stats["retried"] += 1
            session.commit()
    finally:
        if owns_client:
            http.close()
    return stats


def replay(session: Session, delivery_ids: list[uuid.UUID]) -> int:
    rows = list(session.scalars(select(WebhookDelivery).where(WebhookDelivery.id.in_(delivery_ids))))
    if len(rows) != len(set(delivery_ids)):
        raise NotFoundError("webhook_delivery")
    for row in rows:
        row.status = "PENDING"
        row.attempts = 0
        row.next_attempt_at = None
        row.last_error = None
    session.commit()
    return len(rows)


# ---------------------------------------------------------------------------
# Job handlers
# ---------------------------------------------------------------------------
def _dispatch_handler(job_ctx: JobContext) -> dict[str, Any]:
    payload = job_ctx.job.payload or {}
    event = DomainEvent(
        id=uuid.UUID(payload["id"]),
        event_type=payload["type"],
        aggregate_type=payload.get("aggregate_type", ""),
        aggregate_id=payload.get("aggregate_id", ""),
        tenant_id=job_ctx.tenant_id,
        payload=payload.get("data", {}),
        occurred_at=utcnow(),
        trace_id=payload.get("trace_id"),
    )
    created = dispatch_event(job_ctx.session, event)
    return {"deliveries_created": created}


def _deliver_handler(job_ctx: JobContext) -> dict[str, Any]:
    return deliver_pending(job_ctx.session, limit=int((job_ctx.job.payload or {}).get("limit", 50)))


register_handler("webhooks.dispatch", _dispatch_handler)
register_handler("webhooks.deliver", _deliver_handler)


def enqueue_delivery(session: Session) -> Job | None:  # pragma: no cover - convenience
    from cmms.platform.jobs.service import enqueue

    return enqueue(session, "webhooks.deliver", {}, priority=6)
