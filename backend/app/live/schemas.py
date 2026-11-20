"""Response shapes of live training: never ids, join links or recording URLs on the card."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.live.states import Status
from app.trainers.schemas import Portrait

Platform = Literal["zoom", "teams"]
Language = Literal["ar", "en"]
When = Literal["upcoming", "past"]


class PathRef(BaseModel):
    """The path a session belongs to, by slug and title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class SessionTrainer(BaseModel):
    """The trainer who teaches a session, as the card shows them."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized
    portrait: Portrait | None
    photo_url: str | None


class LiveSessionCard(BaseModel):
    """One session in a list or on the calendar; `status` is as of the request."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    platform: Platform
    status: Status
    has_recording: bool
    path: PathRef
    trainer: SessionTrainer
