"""Response shapes of the student's live sessions: no ids, never a recording URL."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.core.pagination import Page
from app.live.schemas import LivePathRef, Platform
from app.live.states import Status


class MyLiveTrainer(BaseModel):
    """The trainer named on a session card."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized


class MyLiveSession(BaseModel):
    """One registered session (design S05 card); `join_url` only inside the join window."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    platform: Platform
    status: Status
    join_opens_at: datetime
    join_url: str | None
    has_recording: bool
    trainer: MyLiveTrainer
    path: LivePathRef


class MyLiveSessionsPage(Page[MyLiveSession]):
    """One page of the student's registered sessions or recordings."""


class StudentBadges(BaseModel):
    """Numbers on the student panel's side menu (design `PanelSide`)."""

    model_config = ConfigDict(extra="forbid")

    live: int
