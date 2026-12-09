"""Language-aware search with permission and classification trimming.

REQ-PLT-107, REQ-I18-005, REQ-PLT-037.  The index is a plain table so it works
on every supported database; PostgreSQL deployments add a ``pg_trgm`` GIN
index (see migrations) for ranked similarity.  Arabic text is normalized
(diacritics, alef/hamza, taa marbuta) and Chinese text is segmented into
character bigrams so recall does not depend on a tokenizer.
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from cmms.platform.authz.permissions import grants
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ValidationError
from cmms.platform.kernel.time import utcnow
from cmms.platform.services.models import SearchIndex

__all__ = [
    "CLASSIFICATION_RANK",
    "clearance",
    "index_entity",
    "normalize_text",
    "remove_from_index",
    "search",
]

CLASSIFICATION_RANK = {"public": 0, "internal": 1, "confidential": 2, "ot-sensitive": 3}

#: Permission that grants visibility of each indexed entity type.
READ_PERMISSION = {
    "asset": "assets.asset.read",
    "location": "assets.location.read",
    "work_order": "orders.work_order.read",
    "work_request": "demand.request.read",
    "pm_plan": "programs.plan.read",
    "item": "inventory.item.read",
    "document": "knowledge.document.read",
    "permit": "safety.permit.read",
    "signal": "signals.signal.read",
    "condition_event": "conditions.event.read",
    "proposal": "agents.proposal.read",
    "failure_code": "reliability.failure_code.read",
    "comment": "collab.message.read",
}

_ARABIC_DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")
_ARABIC_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي", "ؤ": "و", "ئ": "ي"})
_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def normalize_text(text: str) -> str:
    """Normalize text for indexing and querying."""
    if not text:
        return ""
    value = unicodedata.normalize("NFKC", text).lower()
    value = _ARABIC_DIACRITICS.sub("", value).translate(_ARABIC_MAP)
    # Separate CJK characters so bigrams can be matched with LIKE.
    value = _CJK.sub(lambda m: f" {m.group(0)} ", value)
    return re.sub(r"\s+", " ", value).strip()


def _query_terms(query: str) -> list[str]:
    normalized = normalize_text(query)
    terms = [term for term in normalized.split(" ") if term]
    bigrams: list[str] = []
    for term in terms:
        if _CJK.search(term) and len(term) > 1:
            bigrams.extend(term[i : i + 2] for i in range(len(term) - 1))
    return list(dict.fromkeys([*terms, *bigrams]))


def index_entity(
    session: Session,
    *,
    entity_type: str,
    entity_id: uuid.UUID,
    title: str,
    content: str,
    locale: str = "en",
    classification: str = "internal",
    site_id: uuid.UUID | None = None,
    reference: str | None = None,
    extra: dict[str, Any] | None = None,
) -> SearchIndex:
    """Insert or refresh one index row."""
    row = session.execute(
        select(SearchIndex).where(SearchIndex.entity_type == entity_type, SearchIndex.entity_id == entity_id)
    ).scalar_one_or_none()
    if row is None:
        row = SearchIndex(entity_type=entity_type, entity_id=entity_id)
        session.add(row)
    row.title = title[:512]
    row.content = content
    row.content_norm = normalize_text(f"{title} {reference or ''} {content}")
    row.locale = locale
    row.classification = classification
    row.site_id = site_id
    row.reference = reference
    row.extra = extra or {}
    row.updated_at = utcnow()
    session.flush()
    return row


def remove_from_index(session: Session, entity_type: str, entity_id: uuid.UUID) -> None:
    row = session.execute(
        select(SearchIndex).where(SearchIndex.entity_type == entity_type, SearchIndex.entity_id == entity_id)
    ).scalar_one_or_none()
    if row is not None:
        session.delete(row)


def clearance(principal: ctx.Principal) -> int:
    """Highest data classification the principal may see."""
    if principal.kind == "system" or principal.has_permission("*"):
        return 3
    if principal.has_permission("conditions.event.read") or principal.has_permission("signals.signal.read"):
        return 3
    if principal.has_permission("platform.audit.read") or principal.has_permission("knowledge.document.read"):
        return 2
    return 1


def search(
    session: Session,
    query: str,
    *,
    types: list[str] | None = None,
    limit: int = 20,
    site_id: uuid.UUID | None = None,
) -> list[dict[str, Any]]:
    """Search the index, trimmed by permission, classification and site scope."""
    terms = _query_terms(query)
    if not terms:
        raise ValidationError("Search query cannot be empty.")
    stmt = select(SearchIndex)
    if types:
        stmt = stmt.where(SearchIndex.entity_type.in_(types))
    if site_id is not None:
        stmt = stmt.where(SearchIndex.site_id == site_id)
    stmt = stmt.where(or_(*[SearchIndex.content_norm.ilike(f"%{term}%") for term in terms]))
    principal = ctx.current_context().principal
    allowed_rank = clearance(principal) if principal else 0
    site_scope = principal.site_ids if principal else frozenset()
    results: list[dict[str, Any]] = []
    for row in session.scalars(stmt.limit(limit * 4)):
        permission = READ_PERMISSION.get(row.entity_type, f"{row.entity_type}.read")
        if principal is not None and principal.kind != "system" and not grants(principal.permissions, permission):
            continue
        if CLASSIFICATION_RANK.get(row.classification, 1) > allowed_rank:
            continue
        if site_scope and row.site_id is not None and row.site_id not in site_scope:
            continue
        haystack = row.content_norm
        score = sum(1 for term in terms if term in haystack) / len(terms)
        results.append(
            {
                "entity_type": row.entity_type,
                "entity_id": str(row.entity_id),
                "title": row.title,
                "reference": row.reference,
                "snippet": row.content[:240],
                "locale": row.locale,
                "classification": row.classification,
                "score": round(score, 3),
                "extra": row.extra,
            }
        )
    results.sort(key=lambda item: (-item["score"], item["title"]))
    return results[:limit]
