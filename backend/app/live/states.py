"""The one rule for where a live session is in time (CONTEXT "Countdown"; spec Decisions)."""

from datetime import datetime, timedelta
from typing import Literal

Status = Literal["upcoming", "starting_soon", "live", "ended"]

STARTING_SOON_WINDOW = timedelta(minutes=10)


def session_status(starts_at: datetime, duration_minutes: int, now: datetime) -> Status:
    """Upcoming until 10 minutes before the start, starting soon until the start, live until
    the end, then ended; a session is upcoming until it ends (ADR 0004)."""
    if now >= starts_at + timedelta(minutes=duration_minutes):
        return "ended"
    if now >= starts_at:
        return "live"
    if now >= starts_at - STARTING_SOON_WINDOW:
        return "starting_soon"
    return "upcoming"


def can_join(starts_at: datetime, duration_minutes: int, now: datetime) -> bool:
    """The join link is available from 10 minutes before the start until the end (spec
    feature 2): the same instants as `starting_soon` and `live`."""
    return session_status(starts_at, duration_minutes, now) in ("starting_soon", "live")
