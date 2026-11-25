"""Response shapes of the community: never an author id, email, `reason` or `hidden_at`."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.core.pagination import Page
from app.roadmaps.schemas import CoverKind

Kind = Literal["article", "video", "exercise", "book", "cheatsheet"]


class TopicRef(BaseModel):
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
    topic: TopicRef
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
