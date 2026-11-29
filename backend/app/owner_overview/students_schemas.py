"""Shapes of the students API (spec "Feature 3"); a student is shown by display name only."""

from datetime import date
from typing import Literal

from app.core.i18n import Localized
from app.core.pagination import Page
from app.owner_overview.schemas import LastFinished, OwnerTopicRef, _Shape

StudentFlag = Literal["risk", "new", "active", "steady"]
StudentGroup = Literal["risk", "active", "new", "all"]
StopState = Literal["done", "current", "todo"]
StudentHintCode = Literal["finished", "stalled", "not_started", "steady", "quiet"]


class OwnerStudentRow(_Shape):
    """One line of the students table."""

    student_id: int
    name: str
    flag: StudentFlag
    last_finished: LastFinished | None
    target_depth: int
    percent: int
    last_activity_on: date | None
    days_inactive: int | None
    joined_on: date


class OwnerStudentCounts(_Shape):
    """How many students each group holds; they ignore the chosen group and the search."""

    risk: int
    active: int
    new: int
    all: int


class OwnerStudentPage(Page[OwnerStudentRow]):
    """One page of students with the group counts."""

    counts: OwnerStudentCounts


class OwnerStudentStop(_Shape):
    """One counted topic on the student's route and where the student stands on it."""

    slug: str
    title: Localized
    state: StopState


class OwnerStudentHint(_Shape):
    """A rule-based note about the student, rendered from a code by the frontend."""

    code: StudentHintCode
    topic: OwnerTopicRef | None
    depth: int | None
    days: int | None


class OwnerStudentDetail(OwnerStudentRow):
    """The side panel: the row plus route position, eight weeks of activity and a hint."""

    stops: list[OwnerStudentStop]
    weeks: list[int]
    active_weeks: int
    hint: OwnerStudentHint
