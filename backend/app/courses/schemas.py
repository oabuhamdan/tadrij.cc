"""Response shapes of the course catalogue: never ids, timestamps or display order."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.roadmaps.schemas import CoverKind, Owner

Level = Literal["essentials", "practitioner", "mastery"]


class CoursePathRef(BaseModel):
    """A path named by its slug and title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class CourseCard(BaseModel):
    """One course in the catalogue; `path` is the first path the course feeds, if any."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    cover_kind: CoverKind
    lesson_count: int
    duration_minutes: int
    trainer: Owner
    path: CoursePathRef | None


class CoursePath(BaseModel):
    """A filter choice: a live path that has published courses, and how many."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    course_count: int


class DetailTrainer(Owner):
    """The trainer of a course page, plus the live path they own, if any."""

    owns_path: CoursePathRef | None


class Part(BaseModel):
    """A topic of a path that the course feeds, at which levels ("part of" chip)."""

    model_config = ConfigDict(extra="forbid")

    path: CoursePathRef
    topic: CoursePathRef
    levels: list[Level]


class LessonItem(BaseModel):
    """One lesson; `video_url` is null when the stored link is missing or not embeddable."""

    model_config = ConfigDict(extra="forbid")

    position: int
    title: Localized
    duration_seconds: int
    video_url: str | None


class CourseDetail(BaseModel):
    """The public course page (P05): card fields, about text, parts and lessons."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    about: Localized
    cover_kind: CoverKind
    lesson_count: int
    duration_minutes: int
    trainer: DetailTrainer
    path: CoursePathRef | None
    parts: list[Part]
    lessons: list[LessonItem]


class CourseProgress(BaseModel):
    """What the signed-in student has done in one course (P05 track panel, S04 data)."""

    model_config = ConfigDict(extra="forbid")

    tracking: bool
    finished_positions: list[int]
    finished_count: int
    lesson_count: int
    next_position: int | None
    completed_at: datetime | None
