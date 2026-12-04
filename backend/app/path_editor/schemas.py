"""Shapes of the owner API for the editor shell: no ids, no timestamps."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.roadmap_map.schemas import DepthPosition, NodeKind, PathLinkOut

PathStatus = Literal["draft", "coming_soon", "live"]


class EditorOwnedPath(BaseModel):
    """One path of the owner's picker."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    status: PathStatus


class ParentRef(BaseModel):
    """A node another node comes after."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class EditorNode(BaseModel):
    """A topic, fork or milestone as the editor's map and "comes after" select show it."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    kind: NodeKind
    title: Localized
    comes_after: list[ParentRef]
    levels_available: int
    map_x: int | None
    map_y: int | None
    from_depth: int
    positions: list[DepthPosition]


class EditorStats(BaseModel):
    """The four stat chips (counts over `topic` nodes)."""

    model_config = ConfigDict(extra="forbid")

    topics: int
    resources: int
    unavailable_levels: int
    resources_missing_details: int


class EditorOverview(BaseModel):
    """Everything the editor header, stats, tabs and map need in one response."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    status: PathStatus
    last_published_on: date | None
    has_unpublished_changes: bool
    readiness_percent: int
    stats: EditorStats
    links: list[PathLinkOut]
    topics: list[EditorNode]


class PublishResult(BaseModel):
    """What the page shows after a publish."""

    model_config = ConfigDict(extra="forbid")

    last_published_on: date
    has_unpublished_changes: Literal[False] = False
