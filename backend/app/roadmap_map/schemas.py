"""Response shapes of the map: one `PathMap`, never ids, timestamps or `display_order`."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.roadmaps.schemas import Audience, Hours, Owner

LinkKind = Literal["discord", "telegram", "whatsapp", "github", "youtube", "link"]
NodeKind = Literal["topic", "fork", "milestone"]


class PathLinkOut(BaseModel):
    """One community link of the path's owner, opened in a new tab."""

    model_config = ConfigDict(extra="forbid")

    kind: LinkKind
    label: Localized
    url: str


class DepthPosition(BaseModel):
    """Where a node is drawn at one depth (1 essentials, 2 practitioner, 3 mastery) when that
    differs from its base position."""

    model_config = ConfigDict(extra="forbid")

    depth: int
    map_x: int
    map_y: int


class MapNode(BaseModel):
    """One node of the map: a topic, the fork or the milestone, with where it is drawn.

    `from_depth` is the shallowest depth (1..3) it appears at and `positions` its per-depth
    overrides, so the client can switch depth without a request. With a `depth` query, `map_x`,
    `map_y` and `comes_after` already apply that depth."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    kind: NodeKind
    title: Localized
    short_title: Localized
    description: Localized | None
    step: int
    step_position: int
    map_x: int | None
    map_y: int | None
    available_levels: int
    comes_after: list[str]
    from_depth: int
    positions: list[DepthPosition]


class PathMap(BaseModel):
    """A live path as the map page shows it: header, links and nodes in route order."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    audience: Audience
    hours: Hours
    owner: Owner | None  # null when the owner's trainer profile is unlisted (ADR 0018)
    last_reviewed_on: date | None
    links: list[PathLinkOut]
    topic_count: int
    nodes: list[MapNode]


DepthName = Literal["essentials", "practitioner", "mastery"]
ResourceKind = Literal["video", "article", "book", "project"]
ResourceLanguage = Literal["ar", "en"]  # the language the linked material is written in


class Neighbour(BaseModel):
    """A node next to the topic on the route ("comes after" or "leads to")."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class ResourceLinkOut(BaseModel):
    """An extra labelled https link in a resource's details."""

    model_config = ConfigDict(extra="forbid")

    label: Localized
    url: str


class ResourceOut(BaseModel):
    """One source to study; `url` is null for a project (it only expands its details)."""

    model_config = ConfigDict(extra="forbid")

    kind: ResourceKind
    language: ResourceLanguage
    title: Localized
    meta: Localized | None
    url: str | None
    about: Localized | None
    steps: list[Localized]
    links: list[ResourceLinkOut]
    done_when: Localized | None
    tip: Localized | None


class LevelOut(BaseModel):
    """One depth of a topic: what it covers, the time, outcomes, checklist and resources."""

    model_config = ConfigDict(extra="forbid")

    depth: DepthName
    summary: Localized
    hours: int
    outcomes: list[Localized]
    checklist: list[Localized]
    resources: list[ResourceOut]


class TopicDetail(BaseModel):
    """What the topic panel shows; `levels` is empty for a fork or milestone."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    kind: NodeKind
    title: Localized
    description: Localized | None
    comes_after: list[Neighbour]
    leads_to: list[Neighbour]
    levels: list[LevelOut]
