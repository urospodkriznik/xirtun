"""Keeping logged events out of the future.

The extraction model picks each entry's date, and a bare clock time is ambiguous:
"at 7pm I ate..." sent at 2am means yesterday evening, but the model tends to put it on
today's date — 17 hours from now. The diary only records things that already happened,
so that is checkable here rather than left to the prompt.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

# "At 2pm I'm having..." sent at 13:50 is a rounded "now", not yesterday's lunch.
GRACE = timedelta(minutes=30)


def not_in_future(occurred_at: str | None, now: datetime) -> str | None:
    """`occurred_at`, moved back by whole days if it lies ahead of `now`. The clock time
    is what the user stated, so only the date is corrected."""
    if not occurred_at:
        return occurred_at
    try:
        when = datetime.fromisoformat(occurred_at)
    except ValueError:
        return occurred_at  # storage falls back to the logging time

    latest = now + GRACE
    # A naive time is the user's local time.
    instant = when if when.tzinfo else when.replace(tzinfo=now.tzinfo)
    if instant <= latest:
        return occurred_at

    # Ahead only because of its UTC offset (local 19:00 written as 19:00Z): the clock
    # reading is right and the offset is the slip, so don't move it a whole day.
    wall_ahead = when.replace(tzinfo=None) - latest.replace(tzinfo=None)
    if wall_ahead <= timedelta(0):
        return when.replace(tzinfo=now.tzinfo).isoformat()

    return (when - timedelta(days=math.ceil(wall_ahead / timedelta(days=1)))).isoformat()


def keep_in_past(entries: list[dict[str, Any]] | None, now: datetime) -> None:
    """Apply `not_in_future` to each extracted meal/symptom/exercise, in place."""
    for entry in entries or []:
        entry["occurred_at"] = not_in_future(entry.get("occurred_at"), now)
