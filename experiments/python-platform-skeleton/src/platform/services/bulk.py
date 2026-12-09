"""Bulk import/export, data lineage and retention (REQ-PLT-117/121/123)."""

from __future__ import annotations

import csv
import io
import json
import uuid
from collections.abc import Callable, Iterable, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ValidationError
from cmms.platform.kernel.time import utcnow
from cmms.platform.services.models import ImportJob, LineageRecord, RetentionPolicy
from cmms.platform.services.search import CLASSIFICATION_RANK, clearance

__all__ = [
    "Importer",
    "apply_retention",
    "export_csv",
    "export_json",
    "parse_csv",
    "parse_json",
    "record_lineage",
    "run_import",
]

#: ``importer(session, data)`` returns ``"created" | "updated" | "skipped"``.
Importer = Callable[[Session, dict[str, Any]], str]


def parse_csv(text: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(text))
    return [
        {(key or "").strip(): (value.strip() if isinstance(value, str) else value) for key, value in row.items()}
        for row in reader
    ]


def parse_json(text: str) -> list[dict[str, Any]]:
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("rows", [])
    if not isinstance(data, list):
        raise ValidationError("JSON import must be an array of objects (or {'rows': [...]})")
    return [dict(item) for item in data]


def _apply_mapping(row: dict[str, Any], mapping: dict[str, str] | None) -> dict[str, Any]:
    if not mapping:
        return dict(row)
    return {target: row.get(source) for target, source in mapping.items()}


def run_import(
    session: Session,
    *,
    entity_type: str,
    rows: Sequence[dict[str, Any]],
    importer: Importer,
    mode: str = "DRY_RUN",
    mapping: dict[str, str] | None = None,
    file_name: str | None = None,
    content_hash: str | None = None,
    idempotency_key: str | None = None,
    max_errors: int = 500,
) -> ImportJob:
    """Validate (and optionally apply) a batch of rows.

    Every row runs inside its own savepoint, so a bad row never corrupts the
    batch.  ``DRY_RUN`` rolls back every savepoint and reports what would have
    happened.
    """
    if mode not in {"DRY_RUN", "COMMIT"}:
        raise ValidationError("mode must be DRY_RUN or COMMIT.")
    job = ImportJob(
        entity_type=entity_type,
        file_format="CSV",
        mode=mode,
        status="RUNNING",
        file_name=file_name,
        content_hash=content_hash,
        mapping=mapping or {},
        total_rows=len(rows),
        idempotency_key=idempotency_key,
    )
    session.add(job)
    session.flush()
    errors: list[dict[str, Any]] = []
    created = updated = 0
    for index, raw in enumerate(rows, start=1):
        data = _apply_mapping(raw, mapping)
        savepoint = session.begin_nested()
        try:
            outcome = importer(session, data)
            if mode == "DRY_RUN":
                savepoint.rollback()
            else:
                savepoint.commit()
            if outcome == "created":
                created += 1
            elif outcome == "updated":
                updated += 1
        except Exception as exc:  # row-level validation error
            savepoint.rollback()
            if len(errors) < max_errors:
                errors.append({"row": index, "code": type(exc).__name__, "message": str(exc)[:500], "data": data})
        job.valid_rows = created + updated
        job.error_count = len(errors)
    job.errors = errors
    job.created_count = created if mode == "COMMIT" else 0
    job.updated_count = updated if mode == "COMMIT" else 0
    job.status = "COMPLETED" if not errors else "COMPLETED_WITH_ERRORS"
    job.finished_at = utcnow()
    job.summary = {
        "mode": mode,
        "would_create": created,
        "would_update": updated,
        "errors": len(errors),
    }
    session.flush()
    audit.record(
        session,
        action="platform.import.completed",
        entity_type="import_job",
        entity_id=job.id,
        after={"entity_type": entity_type, "mode": mode, "total": len(rows), "errors": len(errors)},
    )
    return job


def export_csv(rows: Iterable[dict[str, Any]], columns: Sequence[str]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: _csv_value(row.get(key)) for key in columns})
    return buffer.getvalue()


def export_json(rows: Iterable[dict[str, Any]], columns: Sequence[str] | None = None) -> str:
    payload = [{key: _json_value(row.get(key)) for key in (columns or row.keys())} for row in rows]
    return json.dumps(payload, default=str, ensure_ascii=False)


def _csv_value(value: Any) -> Any:
    if isinstance(value, dict | list):
        return json.dumps(value, default=str, ensure_ascii=False)
    return value


def _json_value(value: Any) -> Any:
    if isinstance(value, datetime | uuid.UUID):
        return str(value)
    return value


def filter_by_classification(rows: Iterable[dict[str, Any]], field: str = "classification") -> list[dict[str, Any]]:
    """Drop rows the current principal is not cleared to export (CON-043)."""
    principal = ctx.current_context().principal
    allowed = clearance(principal) if principal else 0
    return [row for row in rows if CLASSIFICATION_RANK.get(str(row.get(field, "internal")), 1) <= allowed]


def record_lineage(
    session: Session,
    *,
    source_type: str,
    target_type: str,
    target_id: uuid.UUID,
    operation: str,
    source_ref: str | None = None,
    details: dict[str, Any] | None = None,
) -> LineageRecord:
    """Record where a record came from (import, integration, agent ...)."""
    request = ctx.current_context()
    record = LineageRecord(
        source_type=source_type,
        source_ref=source_ref,
        target_type=target_type,
        target_id=target_id,
        operation=operation,
        actor_id=request.principal.id if request.principal else None,
        agent_id=request.agent_id,
        details=details or {},
        occurred_at=utcnow(),
    )
    session.add(record)
    session.flush()
    return record


def apply_retention(
    session: Session,
    entity_type: str,
    *,
    deleter: Callable[[Session, datetime], int],
    now: datetime | None = None,
) -> int:
    """Apply the retention policy of ``entity_type``; legal hold blocks purges."""
    policy = session.execute(
        select(RetentionPolicy).where(RetentionPolicy.entity_type == entity_type)
    ).scalar_one_or_none()
    if policy is None or not policy.is_active or policy.legal_hold:
        return 0
    cutoff = (now or utcnow()).replace(microsecond=0)
    from datetime import timedelta

    threshold = cutoff - timedelta(days=policy.retention_days)
    affected = deleter(session, threshold)
    if affected:
        audit.record(
            session,
            action="platform.retention.applied",
            entity_type=entity_type,
            entity_id=entity_type,
            after={"action": policy.action, "threshold": threshold.isoformat(), "affected": affected},
        )
    return affected
