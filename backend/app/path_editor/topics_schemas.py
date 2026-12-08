"""Shapes of the topic writes (O03 "topic map"): create, rename or move; no ids."""

from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.contributions.text import clean_text
from app.core.schema_limits import shown_limits
from app.path_editor.schemas import EditorNode
from app.roadmap_map.models import MAX_COORDINATE
from app.roadmap_map.schemas import NodeKind

MAX_TITLE_LENGTH = 120
MAX_RAW_TITLE_LENGTH = 1000  # a guard against huge bodies; the 120 rule runs after trimming
MAX_SLUG_LENGTH = 64


def _title(value: str) -> str:
    return clean_text(value, 1, MAX_TITLE_LENGTH, one_line=True)


TopicText = Annotated[
    str,
    StringConstraints(max_length=MAX_RAW_TITLE_LENGTH),
    AfterValidator(_title),
    shown_limits(1, MAX_TITLE_LENGTH),
]
ParentSlug = Annotated[str, StringConstraints(max_length=MAX_SLUG_LENGTH)]
FromDepth = Annotated[int, Field(ge=1, le=3)]


class TopicTitle(BaseModel):
    """A node title in both languages, each 1..120 characters after trimming."""

    model_config = ConfigDict(extra="forbid")

    ar: TopicText
    en: TopicText


class CreateTopicBody(BaseModel):
    """Add a topic, fork or milestone after `comes_after` (null only for the first topic)."""

    model_config = ConfigDict(extra="forbid")

    kind: NodeKind
    title: TopicTitle
    comes_after: ParentSlug | None = None


class UpdateTopicBody(BaseModel):
    """Rename, re-parent and/or set from which depth a topic appears (1..3); an absent field
    stays, `comes_after: null` makes it the first topic."""

    model_config = ConfigDict(extra="forbid")

    title: TopicTitle | None = None
    comes_after: ParentSlug | None = None
    from_depth: FromDepth | None = None

    @model_validator(mode="after")
    def _at_least_one_field(self) -> Self:
        sent = self.model_fields_set
        if not sent & {"title", "comes_after", "from_depth"}:
            raise ValueError("send a title, comes_after or from_depth")
        if ("title" in sent and self.title is None) or (
            "from_depth" in sent and self.from_depth is None
        ):
            raise ValueError("title and from_depth cannot be null")
        return self


class PositionBody(BaseModel):
    """Where to draw a node at one depth; coordinates in the base map range 0..2000."""

    model_config = ConfigDict(extra="forbid")

    map_x: int = Field(ge=0, le=MAX_COORDINATE)
    map_y: int = Field(ge=0, le=MAX_COORDINATE)


class EditorNodesOut(BaseModel):
    """The whole path's nodes in route order (steps may change when a node moves)."""

    model_config = ConfigDict(extra="forbid")

    topics: list[EditorNode]
