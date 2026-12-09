"""UUIDv7 identifiers (RFC 9562) — time-ordered, immutable, never reused.

REQ-PLT-020: every entity uses an immutable UUIDv7 id that is distinct from
human-readable tags.  Time ordering keeps B-tree inserts local and makes
keyset pagination on ``id`` equivalent to creation order.
"""

from __future__ import annotations

import secrets
import threading
import time
import uuid

__all__ = ["NIL_UUID", "new_id", "parse_id", "uuid7", "uuid7_timestamp"]

NIL_UUID = uuid.UUID(int=0)

_lock = threading.Lock()
_last_ms = -1
_seq = 0

_TS_MASK = (1 << 48) - 1
_SEQ_MASK = (1 << 12) - 1
_RAND_MASK = (1 << 62) - 1


def uuid7() -> uuid.UUID:
    """Return a monotonically increasing UUIDv7.

    Within one process ids created in the same millisecond are ordered by a
    12-bit sequence.  When the sequence is exhausted the timestamp is advanced
    by one millisecond so ordering is never violated (at most ~4 s of drift
    per 4096 ids/ms burst).
    """
    global _last_ms, _seq
    with _lock:
        ms = time.time_ns() // 1_000_000
        if ms <= _last_ms:
            _seq += 1
            if _seq > _SEQ_MASK:
                _seq = 0
                _last_ms += 1
            ms = _last_ms
        else:
            _last_ms = ms
            _seq = 0
        timestamp = ms & _TS_MASK
        seq = _seq & _SEQ_MASK
    rand_b = secrets.randbits(62) & _RAND_MASK
    value = (timestamp << 80) | (0x7 << 76) | (seq << 64) | (0b10 << 62) | rand_b
    return uuid.UUID(int=value)


def new_id() -> uuid.UUID:
    """Alias used as the default for primary keys."""
    return uuid7()


def uuid7_timestamp(value: uuid.UUID) -> float:
    """Return the Unix timestamp (seconds) embedded in a UUIDv7."""
    if value.version != 7:
        raise ValueError(f"{value} is not a UUIDv7")
    return (value.int >> 80) / 1000.0


def parse_id(value: str | uuid.UUID) -> uuid.UUID:
    """Parse an id from a path/query parameter, raising a 422 on bad input."""
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid identifier: {value!r}") from exc
