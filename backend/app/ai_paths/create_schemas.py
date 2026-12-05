"""Shapes of `POST /api/ai/paths` (and the MCP tool `create_path`): one whole draft path.

Every text uses the path editor's own types, so a text the editor refuses is refused here with
the same limit. Unknown keys are 422 everywhere: a model cannot set a status, owner, audience,
path hours, cover, links, positions or contributions (spec feature 3, ADR 0017).
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.admin_paths.schemas import AdminPathSummary, AdminPathTitle
from app.core.i18n import Localized
from app.path_editor.levels_schemas import LevelBody, ResourceBody
from app.path_editor.topics_schemas import TopicTitle
from app.roadmap_map.schemas import NodeKind

MAX_TOPICS = 30
MAX_LEVELS = 3
MAX_RESOURCES_PER_LEVEL = 8
MAX_RESOURCES_PER_CALL = 150
MAX_FIELD_SLUG = 64
REF_PATTERN = r"^[a-z0-9_-]{1,32}$"

Ref = Annotated[
    str, Field(pattern=REF_PATTERN, description="A name you choose, unique in the call.")
]


class AiLevelBody(LevelBody):
    """One level of a topic: its position in `levels` is its depth (first = depth 1)."""

    resources: Annotated[
        list[ResourceBody], Field(max_length=MAX_RESOURCES_PER_LEVEL, default_factory=list)
    ]


class AiTopicBody(BaseModel):
    """A topic, fork or milestone; `levels` only for a topic (a fork or milestone has none)."""

    model_config = ConfigDict(extra="forbid")

    ref: Ref
    kind: NodeKind = "topic"
    title: TopicTitle
    comes_after: Annotated[
        str | None,
        Field(
            pattern=REF_PATTERN,
            description="The `ref` of an earlier item; null only for the first topic.",
        ),
    ] = None
    levels: Annotated[list[AiLevelBody], Field(max_length=MAX_LEVELS, default_factory=list)]


class AiPathCreateBody(BaseModel):
    """A whole draft path: titles, summary, field and its topics in route order."""

    model_config = ConfigDict(extra="forbid")

    title: AdminPathTitle
    summary: AdminPathSummary
    field: Annotated[str, Field(max_length=MAX_FIELD_SLUG, description="A slug from list_fields.")]
    topics: Annotated[list[AiTopicBody], Field(min_length=1, max_length=MAX_TOPICS)]


class AiCreatedPath(BaseModel):
    """The new path as the model needs it: slug, titles and its status (always `draft`)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    status: str


class AiCreatedTopic(BaseModel):
    """The slug the topic service gave the item the model called `ref`."""

    model_config = ConfigDict(extra="forbid")

    ref: str
    slug: str


class AiPathCreated(BaseModel):
    """The answer of a successful creation; `editor_url` opens the draft for review."""

    model_config = ConfigDict(extra="forbid")

    path: AiCreatedPath
    topics: list[AiCreatedTopic]
    editor_url: str
