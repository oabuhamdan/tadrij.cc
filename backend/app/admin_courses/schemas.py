"""Shapes of the admin course and live routes: no lesson URL, join link or recording URL."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.contributions.text import clean_text
from app.core.i18n import Localized
from app.core.pagination import Page

MAX_NOTE = 500
RAW_NOTE_LIMIT = 2000  # bounds the work done on a hostile body before the real limit applies

CourseStatus = Literal["draft", "in_review", "published"]
LiveState = Literal["today", "upcoming", "ended_recorded", "ended_no_recording"]


class CourseStatusFilter(StrEnum):
    """`?status=` of the course list."""

    all = "all"
    in_review = "in_review"
    published = "published"
    draft = "draft"


class LiveWhen(StrEnum):
    """`?when=` of the live list."""

    all = "all"
    upcoming = "upcoming"
    ended = "ended"


class AdminCourseTrainer(BaseModel):
    """The course's trainer: slug and bilingual name."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized


class AdminCourseTopic(BaseModel):
    """The first topic a course is part of, with how many other topics it feeds."""

    model_config = ConfigDict(extra="forbid")

    path_slug: str
    path_title: Localized
    topic_title: Localized
    more: int


class AdminCourseRow(BaseModel):
    """One course in the admin list; `review_note` is the last "ask for changes" note."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    status: CourseStatus
    trainer: AdminCourseTrainer
    lesson_count: int
    topic: AdminCourseTopic | None
    review_note: str | None
    updated_at: datetime


class AdminCourseCounts(BaseModel):
    """Courses per status, whatever the filter."""

    model_config = ConfigDict(extra="forbid")

    in_review: int
    published: int
    draft: int


class AdminCoursePage(Page[AdminCourseRow]):
    """A page of courses plus the per-status counts."""

    counts: AdminCourseCounts


class AdminCourseChangesForm(BaseModel):
    """What an admin sends to ask for changes: a plain-text note of 1 to 500 characters."""

    model_config = ConfigDict(extra="forbid")

    note: str = Field(max_length=RAW_NOTE_LIMIT)

    @field_validator("note")
    @classmethod
    def _clean_note(cls, value: str) -> str:
        return clean_text(value, 1, MAX_NOTE, one_line=False)


class AdminLiveRow(BaseModel):
    """One live session in the admin list; never the join link or the recording."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    starts_at: datetime
    duration_minutes: int
    platform: str
    trainer: AdminCourseTrainer
    path_slug: str
    registrations: int
    state: LiveState
