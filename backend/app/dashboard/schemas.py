"""Response shapes of the student dashboard (design S02): no ids, no emails."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.i18n import Localized
from app.live.schemas import LivePathRef
from app.my_live.schemas import MyLiveSession
from app.onboarding.schemas import Depth

StopKind = Literal["topic", "fork", "milestone"]
StopState = Literal["done", "current", "next", "later"]


class Stop(BaseModel):
    """One stop of the five-stop strip; `percent` only on the current topic stop."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    short_title: Localized
    description: Localized | None
    kind: StopKind
    state: StopState
    percent: int | None = Field(ge=0, le=100)


class NextStep(BaseModel):
    """Where "Continue" leads; `depth` and `hours` are null for a fork."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    kind: Literal["topic", "fork"]
    depth: Depth | None
    hours: int | None


class Focus(BaseModel):
    """The path the dashboard continues: target, progress, next step and the stop strip."""

    model_config = ConfigDict(extra="forbid")

    path: LivePathRef
    target: Depth | None
    effective_target: Depth
    percent: int = Field(ge=0, le=100)
    next: NextStep | None
    stops: list[Stop] = Field(max_length=5)


class PathRow(BaseModel):
    """One row of "My paths"."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    target: Depth
    percent: int = Field(ge=0, le=100)
    started_topics: int
    next_title: Localized | None


class DashboardTopicRef(BaseModel):
    """A topic named by slug and title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class Deeper(BaseModel):
    """The "Go deeper?" suggestion: a written level beyond the effective target."""

    model_config = ConfigDict(extra="forbid")

    path: LivePathRef
    topic: DashboardTopicRef
    depth: Depth
    summary: Localized


class Weekly(BaseModel):
    """This week's goal: `saved` is false (and the goal 6) until the student first chooses."""

    model_config = ConfigDict(extra="forbid")

    goal_hours: Literal[2, 4, 6]
    saved: bool
    learned_minutes: int = Field(ge=0)
    ends_at: datetime


class WeeklyGoalForm(BaseModel):
    """Body of `PUT /api/me/weekly-goal`: 2, 4 or 6 hours, nothing else."""

    model_config = ConfigDict(extra="forbid")

    hours: Literal[2, 4, 6]


class Dashboard(BaseModel):
    """Everything the student's home shows (design S02, notes `n_S02`, `n_depth`)."""

    model_config = ConfigDict(extra="forbid")

    focus: Focus | None
    paths: list[PathRow] = Field(max_length=10)
    next_session: MyLiveSession | None
    deeper: Deeper | None
    weekly: Weekly
