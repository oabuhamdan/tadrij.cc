"""Shapes of `PATCH /api/ai/paths/{slug}` (and the MCP tool `update_path`): path-level fields.

The fields are the admin screen's own (`admin_paths.schemas`), so a value it refuses is refused
here with the same limit. There is no `status`: a model changes status only with
`set_path_status`. Unknown keys and an empty body are 422 (ADR 0018).
"""

from datetime import date
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.admin_paths.go_live import GoLive
from app.admin_paths.schemas import (
    MAX_FIELD_SLUG,
    AdminPathSummary,
    AdminPathTitle,
    PathAudience,
)
from app.ai_paths.create_schemas import AiPathHours
from app.ai_paths.read_schemas import ReadStatus
from app.core.media import CoverUrl

MAX_OWNER_SLUG = 64
# Keys that cannot be cleared: sending null for one is refused (cover_url and the owners clear).
REQUIRED_KEYS = ("title", "summary", "field", "audience", "hours", "reviewed_on")

OwnerSlug = Annotated[str, Field(max_length=MAX_OWNER_SLUG)]


class AiPathUpdateBody(BaseModel):
    """The path-level fields to change; send only those. null clears `cover_url`, `owner` and
    `backup_owner`; the other keys cannot be null."""

    model_config = ConfigDict(extra="forbid")

    title: Annotated[AdminPathTitle | None, Field(description="Title in ar and en, 1..120.")] = None
    summary: Annotated[
        AdminPathSummary | None, Field(description="Summary in ar and en, 1..400.")
    ] = None
    field: Annotated[
        str | None,
        Field(max_length=MAX_FIELD_SLUG, description="The `slug` of an item of list_fields."),
    ] = None
    audience: PathAudience | None = None
    hours: Annotated[
        AiPathHours | None,
        Field(description="Whole hours per depth, 1..2000, never smaller at a deeper depth."),
    ] = None
    cover_url: Annotated[
        CoverUrl | None,
        Field(description="https address on the site's media host; null removes the cover."),
    ] = None
    owner: Annotated[
        OwnerSlug | None,
        Field(description="The `slug` of an item of list_owners; null removes the owner."),
    ] = None
    backup_owner: Annotated[
        OwnerSlug | None,
        Field(
            description="The `slug` of an item of list_owners, never the owner's own; "
            "null removes the backup owner. A backup owner needs an owner."
        ),
    ] = None
    reviewed_on: Annotated[
        date | None,
        Field(description="Last review date, YYYY-MM-DD, from 2020 up to today."),
    ] = None

    @model_validator(mode="after")
    def _something_to_change(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("send at least one field")
        for name in REQUIRED_KEYS:
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self


class AiPathStatusBody(BaseModel):
    """`PUT /api/ai/paths/{slug}/status` and the arguments of `set_path_status` after the slug."""

    model_config = ConfigDict(extra="forbid")

    status: Annotated[
        ReadStatus,
        Field(
            description="draft (off the site), coming_soon (listed, not open) or live (public). "
            "live needs an owner, an audience and hours."
        ),
    ]


class AiPathStatusOut(BaseModel):
    """The path's new status, the one it had, and what it still lacks to be live."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    status: ReadStatus
    previous_status: ReadStatus
    go_live: GoLive
