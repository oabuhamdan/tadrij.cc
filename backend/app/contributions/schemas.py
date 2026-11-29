"""Response shapes of the community: never an author id, email, `reason` or `hidden_at`."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.contributions.text import clean_text
from app.core.i18n import Localized
from app.core.media import HttpsUrl
from app.core.pagination import Page
from app.roadmaps.schemas import CoverKind

Kind = Literal["article", "video", "exercise", "book", "cheatsheet"]
FormKind = Literal["article", "video", "exercise", "book"]
"""The kinds the form offers; `cheatsheet` exists only for owner-accepted and seeded rows."""

MIN_TITLE, MAX_TITLE = 3, 160
MIN_REASON, MAX_REASON = 5, 300
RAW_TEXT_LIMIT = 2000  # bounds the work done on a hostile body before the real limits apply


class ContributionTopicRef(BaseModel):
    """The topic a contribution belongs to."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class CommunityContribution(BaseModel):
    """An accepted contribution as the topic panel and the path's contributions page show it.

    `note` is the path owner's reviewer note; `mine` is true for the viewer's own (the useful
    button is disabled) and `voted` is false for a visitor.
    """

    model_config = ConfigDict(extra="forbid")

    id: int
    kind: Kind
    title: str
    url: str
    note: str | None
    depth: int
    topic: ContributionTopicRef
    author_name: str
    decided_at: datetime
    useful_count: int
    voted: bool
    mine: bool
    cover_kind: CoverKind


class CommunityPage(Page[CommunityContribution]):
    """A page of accepted contributions plus the path owner who accepted them."""

    owner_name: Localized | None


class VoteState(BaseModel):
    """A contribution's useful count after a vote change, and whether the viewer's vote stands."""

    model_config = ConfigDict(extra="forbid")

    useful_count: int
    voted: bool


class ContributionIn(BaseModel):
    """The form of a new suggestion; text is sanitised, the link is an https URL."""

    model_config = ConfigDict(extra="forbid")

    kind: FormKind
    depth: int = Field(ge=1, le=3)
    title: str = Field(max_length=RAW_TEXT_LIMIT)
    url: HttpsUrl
    reason: str = Field(max_length=RAW_TEXT_LIMIT)

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        return clean_text(value, MIN_TITLE, MAX_TITLE, one_line=True)

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, value: str) -> str:
        return clean_text(value, MIN_REASON, MAX_REASON, one_line=False)


class ContributionEdit(BaseModel):
    """The fields an author may change when resending; a field left out stays as it is, and
    an empty body just resends. The level cannot change."""

    model_config = ConfigDict(extra="forbid")

    kind: FormKind | None = None
    title: str | None = Field(default=None, max_length=RAW_TEXT_LIMIT)
    url: HttpsUrl | None = None
    reason: str | None = Field(default=None, max_length=RAW_TEXT_LIMIT)

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str | None) -> str | None:
        return None if value is None else clean_text(value, MIN_TITLE, MAX_TITLE, one_line=True)

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, value: str | None) -> str | None:
        return None if value is None else clean_text(value, MIN_REASON, MAX_REASON, one_line=False)


class ContributionPathRef(BaseModel):
    """The path a contribution belongs to, with its owner's name for the note (null if none)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    owner_name: Localized | None = None


class MyContribution(BaseModel):
    """A contribution as its author sees it: with `reason` and the raw status."""

    model_config = ConfigDict(extra="forbid")

    id: int
    status: str
    kind: Kind
    title: str
    url: str
    reason: str
    topic: ContributionTopicRef
    path: ContributionPathRef
    depth: int
    note: str | None
    submitted_at: datetime
    decided_at: datetime | None
    resubmitted_at: datetime | None
    useful_count: int
    can_resend: bool


class TargetTopic(BaseModel):
    """A topic a suggestion can be made for, with the levels it has."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    available_levels: list[int]


class TargetPath(BaseModel):
    """A live path with its suggestable topics, in route order."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    topics: list[TargetTopic]


class ContributionCounts(BaseModel):
    """The author's tab counts; `in_review` includes snoozed rows. They ignore the status filter."""

    model_config = ConfigDict(extra="forbid")

    all: int
    in_review: int
    accepted: int
    changes_requested: int


class MyContributionsPage(Page[MyContribution]):
    """A page of the author's contributions plus the tab counts."""

    counts: ContributionCounts


class OverviewStats(BaseModel):
    """The three tiles: accepted contributions, distinct authors, mean days to a decision.

    `review_days` is null while the path has no decided contribution.
    """

    model_config = ConfigDict(extra="forbid")

    accepted: int
    contributors: int
    review_days: int | None


class TopContributor(BaseModel):
    """An author with accepted contributions in the last 30 days and the topics they helped."""

    model_config = ConfigDict(extra="forbid")

    name: str
    count: int
    topics: list[Localized]


class PathOverview(BaseModel):
    """What the path's contributions page shows beside the cards: owner, numbers, authors,
    and the topics that have accepted contributions (the filter pills)."""

    model_config = ConfigDict(extra="forbid")

    owner_name: Localized | None
    stats: OverviewStats
    top_contributors: list[TopContributor]
    topics: list[ContributionTopicRef]


class RecentContribution(BaseModel):
    """One of the latest accepted contributions, as the Home section words it."""

    model_config = ConfigDict(extra="forbid")

    author_name: str
    kind: Kind
    title: str
    topic: Localized
    path_slug: str
    path_title: Localized
    depth: int
    decided_at: datetime
    owner_name: Localized | None


class RecentContributions(BaseModel):
    """The latest accepted contributions across live paths and how many there are in all."""

    model_config = ConfigDict(extra="forbid")

    items: list[RecentContribution]
    total_accepted: int
