"""Shapes of the read tools (`list_owners`, `list_paths`, `get_path`): ids, slugs and names only,
never an email, account id or password data (ADR 0018)."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.admin_paths.go_live import GoLive, Missing
from app.admin_paths.schemas import AdminPathHours, PathAudience, PathStatus
from app.core.i18n import Localized
from app.fields.schemas import FieldRef
from app.path_editor.levels_schemas import LevelEdit
from app.path_editor.links_schemas import PathLinkEdit
from app.roadmap_map.schemas import DepthPosition, NodeKind

MAX_OWNERS_LIMIT = 100
MAX_PATHS_LIMIT = 50
DEFAULT_PATHS_LIMIT = 20

OwnersLimit = Annotated[int, Field(ge=1, le=MAX_OWNERS_LIMIT)]
PathsLimit = Annotated[int, Field(ge=1, le=MAX_PATHS_LIMIT)]
Offset = Annotated[int, Field(ge=0, le=10_000)]
ReadStatus = Literal["draft", "coming_soon", "live"]


class AiOwnerRow(BaseModel):
    """A trainer profile a path can name as owner or backup owner: slug and name only."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized


class AiGoLive(BaseModel):
    """The short go-live state of a list row: ready, or what is missing."""

    model_config = ConfigDict(extra="forbid")

    ready: bool
    missing: list[Missing]


class AiPathRow(BaseModel):
    """One path in `list_paths`."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    status: PathStatus
    field: FieldRef
    created_by_ai: bool
    topics: int
    go_live: AiGoLive


class AiTopicRead(BaseModel):
    """A topic, fork or milestone of a path: `comes_after` holds topic slugs, and `levels` has
    the three depths (empty for a fork or milestone). `map_x`/`map_y` are the base position
    (null if none); `positions` are the per-depth map overrides (empty: the base applies at
    every depth), as the editor's node shows them."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    kind: NodeKind
    title: Localized
    comes_after: list[str]
    from_depth: int
    map_x: int | None
    map_y: int | None
    levels: list[LevelEdit]
    positions: list[DepthPosition]


class AiPathHeader(BaseModel):
    """The path-level fields of a path: what `get_path` starts with and `update_path` returns."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    status: PathStatus
    field: FieldRef
    audience: PathAudience | None
    hours: AdminPathHours | None
    cover_url: str | None
    owner: AiOwnerRow | None
    backup_owner: AiOwnerRow | None
    last_reviewed_on: date | None
    go_live: GoLive


class AiPathDetail(AiPathHeader):
    """A whole path as `get_path` returns it, with what it lacks to go live."""

    created_by_ai: bool
    links: list[PathLinkEdit]
    topics: list[AiTopicRead]
    editor_url: str
