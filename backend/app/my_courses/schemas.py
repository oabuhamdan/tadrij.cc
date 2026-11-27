"""Response shapes of the student's course list: no ids, no fields beyond the design's row."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.core.pagination import Page
from app.roadmaps.schemas import CoverKind


class CourseTrainer(BaseModel):
    """The trainer named under a course title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized


class NextLesson(BaseModel):
    """The first lesson the student has not finished."""

    model_config = ConfigDict(extra="forbid")

    position: int
    title: Localized
    minutes: int


class MyCourse(BaseModel):
    """One tracked course with the student's progress (design S04 row)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    cover_kind: CoverKind
    trainer: CourseTrainer
    lesson_count: int
    finished_count: int
    percent: int
    next_lesson: NextLesson | None
    tracked_at: datetime
    completed_at: datetime | None


class TabCounts(BaseModel):
    """Both tab numbers, whichever tab is shown."""

    model_config = ConfigDict(extra="forbid")

    in_progress: int
    completed: int


class MyCoursesPage(Page[MyCourse]):
    """A page of one tab plus the counts of both tabs."""

    model_config = ConfigDict(extra="forbid")

    counts: TabCounts
