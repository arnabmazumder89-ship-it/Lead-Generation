"""Time helpers.

Everything that records a moment goes through `utcnow()`. It returns an
*aware* UTC datetime, which is what the timestamptz columns store and what the
API serialises with an explicit `+00:00` offset.

Why not `datetime.utcnow()`: it returns a naive datetime that merely happens to
hold UTC. Nothing carries that fact, so it compares equal-ish to local-time
values and silently produces wrong arithmetic. It is deprecated as of Python
3.12 for exactly that reason.
"""
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current time as a timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)
