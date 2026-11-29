"""Shapes of the owner overview API (spec "Feature 2"); students show a name only."""

from datetime import date, datetime
from enum import IntEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized

PathStatus = Literal["draft", "coming_soon", "live"]
HealthState = Literal["good", "watch", "bad", "no_data"]
HintCode = Literal["no_data", "weak_level", "healthy", "watch"]
ChangeKind = Literal["count", "share", "points", "percent"]
AttentionKind = Literal["levels_to_update", "students_stalled"]


class OwnerOverviewDays(IntEnum):
    """The period buttons: 7, 30 or 90 days."""

    week = 7
    month = 30
    quarter = 90


class _Shape(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PathHeader(_Shape):
    """The path being looked at."""

    slug: str
    title: Localized
    status: PathStatus
    last_reviewed_on: date | None


class OwnerKpi(_Shape):
    """One headline number, its change over the period and a trend of 2 to 30 points."""

    value: int
    change: int | None
    change_kind: ChangeKind
    series: list[int]


class Kpis(_Shape):
    """The four headline numbers."""

    students: OwnerKpi
    active: OwnerKpi
    first_topic: OwnerKpi
    levels_finished: OwnerKpi


class OwnerTopicRef(_Shape):
    """A topic by slug and title."""

    slug: str
    title: Localized


class LevelToUpdate(_Shape):
    """The first level that loses learners: its topic, depth and continuation rate."""

    topic: OwnerTopicRef
    depth: int
    rate: int


class AttentionItem(_Shape):
    """One "needs your attention" tile; `detail` is set for `levels_to_update` only."""

    kind: AttentionKind
    count: int
    detail: LevelToUpdate | None


class LevelHealth(_Shape):
    """One depth of a stop: whether it is written, who finished it, whether it loses learners."""

    depth: int
    offered: bool
    share: int | None
    needs_update: bool


class Hint(_Shape):
    """A rule-based explanation, rendered from a code by the frontend."""

    code: HintCode
    depth: int | None
    rate: int | None


class StopHealth(_Shape):
    """How the students fare on one topic stop."""

    slug: str
    title: Localized
    started: int
    essentials_share: int
    state: HealthState
    levels: list[LevelHealth]
    hint: Hint


class LastFinished(_Shape):
    """The last level a student finished."""

    topic: OwnerTopicRef
    depth: int


class AtRiskItem(_Shape):
    """A stalled student: display name only."""

    student_id: int
    name: str
    last_finished: LastFinished
    days_inactive: int


class AtRisk(_Shape):
    """The stalled students: how many, and the longest idle."""

    total: int
    items: list[AtRiskItem]


class SessionCard(_Shape):
    """The owner's next live session on the path."""

    slug: str
    title: Localized
    starts_at: datetime
    platform: str
    registered: int
    linked_topic: OwnerTopicRef | None
    needs_recording: bool


class EndedSession(_Shape):
    """A past session that still has no recording."""

    slug: str
    title: Localized
    ended_at: datetime


class OwnerOverview(_Shape):
    """The O01 screen."""

    path: PathHeader
    today: date
    days: int
    kpis: Kpis
    attention: list[AttentionItem]
    health: list[StopHealth]
    at_risk: AtRisk
    next_session: SessionCard | None
    recent_ended_without_recording: EndedSession | None
