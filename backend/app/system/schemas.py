"""Response shapes of the system endpoints."""

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, field_serializer


class HealthOut(BaseModel):
    """The API is up and the database answers."""

    status: Literal["ok"]


class TimeOut(BaseModel):
    """The app clock: now (UTC, second precision), the platform zone, and whether it is frozen."""

    now: datetime
    timezone: str
    frozen: bool

    @field_serializer("now")
    def _utc_seconds(self, value: datetime) -> str:
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
