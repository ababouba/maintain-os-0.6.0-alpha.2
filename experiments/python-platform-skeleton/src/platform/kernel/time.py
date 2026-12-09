"""Time helpers.  UTC everywhere, timezone-aware datetimes only (CON-073)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

__all__ = ["ensure_utc", "parse_datetime", "utcnow", "utcnow_naive"]


def utcnow() -> datetime:
    """Current time as an aware UTC datetime."""
    return datetime.now(UTC)


def utcnow_naive() -> datetime:
    """Current UTC time without tzinfo (for databases that strip it)."""
    return datetime.now(UTC).replace(tzinfo=None)


def ensure_utc(value: datetime | date | None) -> datetime | None:
    """Normalize a datetime to aware UTC; naive values are assumed UTC."""
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
    return datetime(value.year, value.month, value.day, tzinfo=UTC)


def parse_datetime(value: str) -> datetime:
    """Parse an ISO-8601 string into an aware UTC datetime."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    result = ensure_utc(parsed)
    assert result is not None
    return result


def add_days(value: datetime, days: int) -> datetime:
    """Add whole days to an aware datetime."""
    return value + timedelta(days=days)
