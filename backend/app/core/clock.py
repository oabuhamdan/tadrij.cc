"""The app clock: the single source of "now" (roadmap Decision "Never read the system clock").

`MASAR_NOW` freezes it (tests and e2e, ADR 0004); a frozen clock does not tick. This is the
only module allowed to read the system clock (ruff `banned-api` enforces it elsewhere).
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from app.core.settings import Settings, get_settings


@dataclass(frozen=True)
class Clock:
    """A clock that is either frozen at one instant or follows the system clock."""

    frozen_at: datetime | None
    zone: ZoneInfo

    @classmethod
    def from_settings(cls, settings: Settings) -> "Clock":
        """Build the clock `MASAR_NOW` and `MASAR_TZ` describe."""
        frozen = settings.masar_now.astimezone(UTC) if settings.masar_now else None
        return cls(frozen_at=frozen, zone=settings.zone)

    def now(self) -> datetime:
        """The current instant, timezone-aware in UTC."""
        return self.frozen_at if self.frozen_at is not None else datetime.now(UTC)


_active: Clock | None = None


def configure(settings: Settings) -> None:
    """Make the clock described by `settings` the app clock (called by the app factory)."""
    global _active
    _active = Clock.from_settings(settings)


def _clock() -> Clock:
    global _active
    if _active is None:
        _active = Clock.from_settings(get_settings())
    return _active


def now() -> datetime:
    """The current instant (aware, UTC); `MASAR_NOW` converted to UTC when frozen."""
    return _clock().now()


def is_frozen() -> bool:
    """True when `MASAR_NOW` freezes the clock."""
    return _clock().frozen_at is not None


def zone() -> ZoneInfo:
    """The platform time zone (`MASAR_TZ`, Amman by default)."""
    return _clock().zone


def today() -> date:
    """The calendar date of `now()` in the platform time zone."""
    return now().astimezone(zone()).date()
