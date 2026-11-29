"""Shapes of the topic writes (O03 "topic map"): create, rename or move; no ids."""

from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, model_validator

from app.contributions.text import clean_text
from app.path_editor.schemas import EditorNode
from app.roadmap_map.schemas import NodeKind

MAX_TITLE_LENGTH = 120
MAX_RAW_TITLE_LENGTH = 1000  # a guard against huge bodies; the 120 rule runs after trimming
MAX_SLUG_LENGTH = 64


def _title(value: str) -> str:
    return clean_text(value, 1, MAX_TITLE_LENGTH, one_line=True)


TopicText = Annotated[
    str, StringConstraints(max_length=MAX_RAW_TITLE_LENGTH), AfterValidator(_title)
]
ParentSlug = Annotated[str, StringConstraints(max_length=MAX_SLUG_LENGTH)]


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
    """Rename and/or re-parent a node; an absent field stays, `comes_after: null` makes it
    the first topic."""

    model_config = ConfigDict(extra="forbid")

    title: TopicTitle | None = None
    comes_after: ParentSlug | None = None

    @model_validator(mode="after")
    def _at_least_one_field(self) -> Self:
        if not self.model_fields_set & {"title", "comes_after"} or (
            "title" in self.model_fields_set and self.title is None
        ):
            raise ValueError("send a title or comes_after")
        return self


class EditorNodesOut(BaseModel):
    """The whole path's nodes in route order (steps may change when a node moves)."""

    model_config = ConfigDict(extra="forbid")

    topics: list[EditorNode]
