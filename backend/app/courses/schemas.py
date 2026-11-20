"""Response shapes of the course catalogue: never ids, timestamps or display order."""

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.roadmaps.schemas import CoverKind, Owner


class PathRef(BaseModel):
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
    path: PathRef | None


class CoursePath(BaseModel):
    """A filter choice: a live path that has published courses, and how many."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    course_count: int
