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
Level = Literal["essentials", "practitioner", "mastery"]


class LivePathRef(BaseModel):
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
    path: LivePathRef
    trainer: SessionTrainer


class LinkedTopic(BaseModel):
    """The topic a session is about, by slug and title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class SessionLinked(BaseModel):
    """What a session is linked to: its path and, optionally, a topic and a level."""

    model_config = ConfigDict(extra="forbid")

    path: LivePathRef
    topic: LinkedTopic | None
    level: Level | None


class SessionTrainerDetail(SessionTrainer):
    """The trainer on the detail page: the card fields plus role and the live paths owned."""

    role: Localized
    owner_of: list[LivePathRef]


class RegistrationState(BaseModel):
    """A student's registration; `join_url` and `can_join` only inside the join window."""

    model_config = ConfigDict(extra="forbid")

    registered: bool
    join_url: str | None
    can_join: bool


class LiveSessionDetail(LiveSessionCard):
    """One session page (P07); `viewer` is null for a visitor."""

    description: Localized | None
    prepare: list[Localized]
    linked: SessionLinked
    trainer: SessionTrainerDetail
    recording_url: str | None
    recording_embed_url: str | None
    viewer: RegistrationState | None


class CalendarWindow(BaseModel):
    """The calendar response: every session whose start falls inside the requested window."""

    model_config = ConfigDict(extra="forbid")

    items: list[LiveSessionCard]
