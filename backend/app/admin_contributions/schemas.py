"""Shapes of the report routes: never a reporter, an author id or email, nor `hidden_at`."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.contributions.text import clean_text
from app.core.i18n import Localized
from app.core.pagination import Page

MIN_REASON, MAX_REASON = 5, 300
RAW_TEXT_LIMIT = 2000  # bounds the work done on a hostile body before the real limits apply


class ContribReportForm(BaseModel):
    """What a learner sends to report a contribution: a plain-text reason of 5 to 300 characters."""

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(max_length=RAW_TEXT_LIMIT)

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, value: str) -> str:
        return clean_text(value, MIN_REASON, MAX_REASON, one_line=False)


class ContribReportAck(BaseModel):
    """The answer to a report: it was stored."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["reported"] = "reported"


class AdminContribAuthor(BaseModel):
    """The author's display name only."""

    model_config = ConfigDict(extra="forbid")

    name: str


class AdminContribRef(BaseModel):
    """A slug and its bilingual title (a path or a topic)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class AdminContribTarget(BaseModel):
    """The reported contribution as the admin sees it; `hidden` is its current state."""

    model_config = ConfigDict(extra="forbid")

    id: int
    title: str
    author: AdminContribAuthor
    path: AdminContribRef
    topic: AdminContribRef
    hidden: bool


class AdminContribReport(BaseModel):
    """One report: its state, the reporter's reason and the contribution; no reporter."""

    model_config = ConfigDict(extra="forbid")

    id: int
    state: Literal["open", "hidden", "kept"]
    reason: str
    reported_at: datetime
    contribution: AdminContribTarget


class AdminContribReportPage(Page[AdminContribReport]):
    """A page of reports plus `open`, the number of open reports whatever the filter."""

    open: int


class AdminContribRestored(BaseModel):
    """The answer to a restore."""

    model_config = ConfigDict(extra="forbid")

    id: int
    hidden: Literal[False] = False


class ReportStateFilter(StrEnum):
    """The `state` filter of the reports list."""

    all = "all"
    open = "open"
    resolved = "resolved"


class AdminContribOwner(BaseModel):
    """A path owner's bilingual display name."""

    model_config = ConfigDict(extra="forbid")

    name: Localized


class AdminContribPathCard(BaseModel):
    """One live path's review speed: counts, average days to decide and acceptance (A05 cards)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    owner: AdminContribOwner | None
    accepted: int
    pending: int
    avg_review_days: float | None
    acceptance_percent: int | None
    waiting_over_5_days: int


class ContribStatusFilter(StrEnum):
    """The `status` filter of the all-contributions table."""

    all = "all"
    in_review = "in_review"
    accepted = "accepted"
    not_accepted = "not_accepted"
    hidden = "hidden"


class AdminContribRow(BaseModel):
    """One contribution in the table: no link, reason, reviewer note or email."""

    model_config = ConfigDict(extra="forbid")

    id: int
    title: str
    author: AdminContribAuthor
    path: AdminContribRef
    topic: AdminContribRef
    state: Literal["hidden", "in_review", "accepted", "changes_requested", "not_accepted"]
    date: datetime
