"""Tags, comments, watchers and the activity feed (REQ-PLT-106)."""

from __future__ import annotations

import re
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cmms.platform import audit
from cmms.platform.audit.models import AuditEvent
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ForbiddenError, NotFoundError, ValidationError
from cmms.platform.kernel.time import utcnow
from cmms.platform.services.models import Comment, Tag, Watcher

__all__ = [
    "activity_feed",
    "add_comment",
    "add_tag",
    "edit_comment",
    "list_comments",
    "list_tags",
    "list_watchers",
    "remove_tag",
    "unwatch",
    "watch",
]

_MENTION_RE = re.compile(r"@([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def _actor() -> uuid.UUID | None:
    principal = ctx.current_context().principal
    return principal.id if principal else None


def add_tag(session: Session, entity_type: str, entity_id: uuid.UUID, tag: str) -> Tag:
    normalized = tag.strip().lower()
    if not normalized or len(normalized) > 64:
        raise ValidationError("A tag must have between 1 and 64 characters.")
    existing = session.execute(
        select(Tag).where(Tag.entity_type == entity_type, Tag.entity_id == entity_id, Tag.tag == normalized)
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    row = Tag(entity_type=entity_type, entity_id=entity_id, tag=normalized, created_by=_actor())
    session.add(row)
    session.flush()
    audit.record(
        session, action="platform.tag.added", entity_type=entity_type, entity_id=entity_id, after={"tag": normalized}
    )
    return row


def remove_tag(session: Session, entity_type: str, entity_id: uuid.UUID, tag: str) -> None:
    normalized = tag.strip().lower()
    row = session.execute(
        select(Tag).where(Tag.entity_type == entity_type, Tag.entity_id == entity_id, Tag.tag == normalized)
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("tag", normalized)
    session.delete(row)
    audit.record(
        session, action="platform.tag.removed", entity_type=entity_type, entity_id=entity_id, before={"tag": normalized}
    )


def list_tags(session: Session, entity_type: str, entity_id: uuid.UUID) -> list[str]:
    return list(
        session.scalars(
            select(Tag.tag).where(Tag.entity_type == entity_type, Tag.entity_id == entity_id).order_by(Tag.tag)
        )
    )


def add_comment(
    session: Session,
    entity_type: str,
    entity_id: uuid.UUID,
    body: str,
    *,
    parent_id: uuid.UUID | None = None,
    classification: str = "internal",
) -> Comment:
    text = body.strip()
    if not text:
        raise ValidationError("Comment body cannot be empty.")
    mentions = sorted({match.lower() for match in _MENTION_RE.findall(text)})
    comment = Comment(
        entity_type=entity_type,
        entity_id=entity_id,
        body=text,
        mentions=mentions,
        parent_id=parent_id,
        classification=classification,
        created_by=_actor(),
        updated_by=_actor(),
    )
    session.add(comment)
    session.flush()
    audit.record(
        session,
        action="platform.comment.added",
        entity_type=entity_type,
        entity_id=entity_id,
        after={"comment_id": str(comment.id), "mentions": mentions},
    )
    return comment


def edit_comment(session: Session, comment_id: uuid.UUID, body: str) -> Comment:
    comment = session.get(Comment, comment_id)
    if comment is None or comment.is_deleted:
        raise NotFoundError("comment", comment_id)
    actor = _actor()
    if actor is not None and comment.created_by not in {None, actor}:
        raise ForbiddenError("Only the author can edit a comment.")
    comment.body = body.strip()
    comment.is_edited = True
    comment.edited_at = utcnow()
    comment.updated_by = actor
    session.flush()
    audit.record(
        session,
        action="platform.comment.edited",
        entity_type=comment.entity_type,
        entity_id=comment.entity_id,
        after={"comment_id": str(comment.id)},
    )
    return comment


def list_comments(session: Session, entity_type: str, entity_id: uuid.UUID, *, limit: int = 100) -> list[Comment]:
    stmt = (
        select(Comment)
        .where(Comment.entity_type == entity_type, Comment.entity_id == entity_id, Comment.is_deleted.is_(False))
        .order_by(Comment.created_at.asc())
        .limit(limit)
    )
    return list(session.scalars(stmt))


def watch(session: Session, entity_type: str, entity_id: uuid.UUID, user_id: uuid.UUID) -> Watcher:
    existing = session.execute(
        select(Watcher).where(
            Watcher.entity_type == entity_type, Watcher.entity_id == entity_id, Watcher.user_id == user_id
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    row = Watcher(entity_type=entity_type, entity_id=entity_id, user_id=user_id, created_by=_actor())
    session.add(row)
    session.flush()
    return row


def unwatch(session: Session, entity_type: str, entity_id: uuid.UUID, user_id: uuid.UUID) -> None:
    row = session.execute(
        select(Watcher).where(
            Watcher.entity_type == entity_type, Watcher.entity_id == entity_id, Watcher.user_id == user_id
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("watcher", user_id)
    session.delete(row)


def list_watchers(session: Session, entity_type: str, entity_id: uuid.UUID) -> list[uuid.UUID]:
    return list(
        session.scalars(
            select(Watcher.user_id).where(Watcher.entity_type == entity_type, Watcher.entity_id == entity_id)
        )
    )


def activity_feed(session: Session, entity_type: str, entity_id: uuid.UUID, *, limit: int = 50) -> list[dict[str, Any]]:
    """Chronological audit activity for one entity (newest first)."""
    rows = session.scalars(
        select(AuditEvent)
        .where(AuditEvent.entity_type == entity_type, AuditEvent.entity_id == str(entity_id))
        .order_by(AuditEvent.seq.desc())
        .limit(limit)
    )
    return [
        {
            "id": str(row.id),
            "seq": row.seq,
            "occurred_at": row.occurred_at.isoformat(),
            "action": row.action,
            "actor": row.actor_name or row.actor_id or row.actor_type,
            "actor_type": row.actor_type,
            "agent_id": row.agent_id,
            "reason": row.reason,
            "trace_id": row.trace_id,
        }
        for row in rows
    ]
