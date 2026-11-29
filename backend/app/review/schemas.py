"""Response shapes of the review queue: never the author's id or email, nor `hidden_at`."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.contributions.schemas import RAW_TEXT_LIMIT, ContributionTopicRef, Kind
from app.contributions.text import clean_text
from app.core.pagination import Page
from app.review.track_record import Trust
from app.roadmaps.schemas import CoverKind

Tab = Literal["waiting", "snoozed", "done"]
Decision = Literal["accept", "request_changes", "duplicate", "snooze", "decline"]
MAX_NOTE = 500


class ReviewAuthor(BaseModel):
    """Who sent the suggestion and how their earlier ones went."""

    model_config = ConfigDict(extra="forbid")

    name: str
    accepted: int
    decided: int
    trust: Trust


class ReviewChecks(BaseModel):
    """What the server can honestly tell about a suggestion; the owner judges the rest."""

    model_config = ConfigDict(extra="forbid")

    secure_link: bool
    not_in_topic: bool
    level_offered: bool


class DuplicateHint(BaseModel):
    """The accepted contribution of the same topic that this one resembles."""

    model_config = ConfigDict(extra="forbid")

    title: str
    author_name: str
    decided_at: datetime


class ReviewItem(BaseModel):
    """One suggestion in the queue, with everything the detail card shows."""

    model_config = ConfigDict(extra="forbid")

    id: int
    status: str
    kind: Kind
    title: str
    url: str
    reason: str
    depth: int
    topic: ContributionTopicRef
    author: ReviewAuthor
    waiting_since: datetime
    decided_at: datetime | None
    snoozed_until: datetime | None
    note: str | None
    cover_kind: CoverKind
    checks: ReviewChecks
    possible_duplicate: DuplicateHint | None
    can_undo: bool


class ReviewTabCounts(BaseModel):
    """Rows per tab; they do not depend on the tab being read."""

    model_config = ConfigDict(extra="forbid")

    waiting: int
    snoozed: int
    done: int


class ReviewQueue(Page[ReviewItem]):
    """A page of the chosen tab plus the numbers of the header and the tabs."""

    counts: ReviewTabCounts
    decided_today: int
    review_days: int | None
    target_review_days: int


class DecisionIn(BaseModel):
    """An owner's answer; the note is plain text, an empty one counts as none."""

    model_config = ConfigDict(extra="forbid")

    decision: Decision
    note: str | None = Field(default=None, max_length=RAW_TEXT_LIMIT)

    @field_validator("note")
    @classmethod
    def _clean_note(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return clean_text(value, 1, MAX_NOTE, one_line=False)
