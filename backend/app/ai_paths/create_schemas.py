"""Shapes of `POST /api/ai/paths` (and the MCP tool `create_path`): one whole draft path.

Every text uses the path editor's own types, so a text the editor refuses is refused here with
the same limit. Unknown keys are 422 everywhere: a model cannot set a status, owner, audience,
path hours, cover, links, positions or contributions (spec feature 3, ADR 0017).
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.admin_paths.schemas import AdminPathSummary, AdminPathTitle
from app.core.i18n import Localized
from app.path_editor.levels_schemas import (
    MAX_CHECKLIST,
    EditorLine200,
    LevelBody,
    ResourceBody,
)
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

    checklist: Annotated[
        list[EditorLine200],
        Field(
            max_length=MAX_CHECKLIST,
            default_factory=list,
            description="What the learner can do after this level, 0..10 items; may be left out.",
        ),
    ]
    resources: Annotated[
        list[ResourceBody],
        Field(
            max_length=MAX_RESOURCES_PER_LEVEL,
            default_factory=list,
            description="Learning resources of this level, 0..8 (at most 150 in the whole call). "
            "Kinds video, article, book need an https `url`; a project has no `url`. "
            "meta, about, done_when and tip must be given in both languages or in neither.",
        ),
    ]


class AiTopicBody(BaseModel):
    """One step of the route (topic, fork or milestone). `ref` is your own name for it, unique in
    the call; `comes_after` is the `ref` of an EARLIER item (null only for the first item)."""

    model_config = ConfigDict(extra="forbid")

    ref: Ref
    kind: NodeKind = Field(
        default="topic",
        description="topic (has levels), fork (a choice between branches) or milestone "
        "(a checkpoint); a fork or milestone has no levels.",
    )
    title: Annotated[TopicTitle, Field(description="Title in Arabic and English, 1..120 each.")]
    comes_after: Annotated[
        str | None,
        Field(
            pattern=REF_PATTERN,
            description="The `ref` of an earlier item; null only for the first topic.",
        ),
    ] = None
    levels: Annotated[
        list[AiLevelBody],
        Field(
            max_length=MAX_LEVELS,
            default_factory=list,
            description="0..3 levels of a topic: the first is depth 1 (the basics), the second "
            "depth 2, the third depth 3 (the deepest). Offer depth 1 first; leave out deeper "
            "levels you cannot fill well.",
        ),
    ]


class AiPathCreateBody(BaseModel):
    """A whole draft path: titles, summary, field and its topics in route order. Every text is
    given in Arabic (`ar`) and English (`en`); both are required."""

    model_config = ConfigDict(extra="forbid")

    title: Annotated[AdminPathTitle, Field(description="Path title, 1..120 per language.")]
    summary: Annotated[
        AdminPathSummary, Field(description="What the path teaches, 1..400 per language.")
    ]
    field: Annotated[
        str,
        Field(
            max_length=MAX_FIELD_SLUG,
            description="The `slug` of one field returned by list_fields; any other value is "
            "refused.",
        ),
    ]
    topics: Annotated[
        list[AiTopicBody],
        Field(
            min_length=1,
            max_length=MAX_TOPICS,
            description="1..30 items in route order. Each item after the first names the earlier "
            "item it follows in `comes_after`.",
        ),
    ]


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
