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


class MapNode(BaseModel):
    """One node of the map: a topic, the fork or the milestone, with where it is drawn."""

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


class PathMap(BaseModel):
    """A live path as the map page shows it: header, links and nodes in route order."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    audience: Audience
    hours: Hours
    owner: Owner
    last_reviewed_on: date | None
    links: list[PathLinkOut]
    topic_count: int
    nodes: list[MapNode]
