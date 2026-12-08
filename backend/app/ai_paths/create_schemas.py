"""Shapes of `POST /api/ai/paths` (and the MCP tool `create_path`): one whole draft path.

Every text uses the path editor's own types, so a text the editor refuses is refused here with
the same limit, and the JSON schema shows that limit (`app.core.schema_limits`). Unknown keys
are 422 everywhere: a model cannot set a status, owner, review date, positions or contributions
(ADR 0017); the path-level audience, hours, cover and links are accepted (spec feature 5).
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.admin_paths.schemas import (
    AdminPathSummary,
    AdminPathTitle,
    PathAudience,
)
from app.admin_paths.update_service import MAX_HOURS as MAX_PATH_HOURS
from app.core.i18n import Localized
from app.core.media import CoverUrl
from app.path_editor.levels_schemas import (
    MAX_CHECKLIST,
    EditorLine200,
    EditorMaybeLine160,
    LevelBody,
    ResourceBody,
    UserUrl,
)
from app.path_editor.links_schemas import MAX_LINKS, PathLinkEdit
from app.path_editor.topics_schemas import TopicTitle
from app.roadmap_map.schemas import NodeKind

MAX_TOPICS = 30
MAX_LEVELS = 3
MAX_RESOURCES_PER_LEVEL = 8
MAX_RESOURCES_PER_CALL = 150
MAX_FIELD_SLUG = 64
# The range is checked by the service (422 `invalid_hours`); the schema shows the real range.
PathHours = Annotated[
    int,
    Field(ge=-100_000, le=100_000, json_schema_extra={"minimum": 1, "maximum": MAX_PATH_HOURS}),
]
MAX_REF = 32
REF_PATTERN = rf"^[a-z0-9_-]{{1,{MAX_REF}}}$"

Ref = Annotated[
    str, Field(pattern=REF_PATTERN, description="A name you choose, unique in the call.")
]


class AiPathHours(BaseModel):
    """Hours per depth of the whole path, 1..2000 each, never smaller at a deeper depth. The
    editor's service refuses a wrong order or range with 422 `invalid_hours`."""

    model_config = ConfigDict(extra="forbid")

    essentials: PathHours
    practitioner: PathHours
    mastery: PathHours


class AiResourceBody(ResourceBody):
    """A resource as the editor takes it, with what a model must know about `meta` and `url`."""

    meta: Annotated[
        EditorMaybeLine160 | None,
        Field(
            description="The duration or format shown beside the resource title, for example "
            "`2 h` or `Self-paced`; not a description (use `about` for that). Both languages "
            "or neither."
        ),
    ] = None
    url: Annotated[
        UserUrl | None,
        Field(
            description="https address of the resource (none for a project). The same address "
            "may be used by several resources, levels or topics: the site has no uniqueness "
            "rule. `links` are extra labelled links, not a place to repeat `url`."
        ),
    ] = None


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
        list[AiResourceBody],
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
            "refused. If no field fits exactly, choose the closest one; never invent a slug and "
            "do not leave it out (an admin can change it later).",
        ),
    ]
    audience: Annotated[
        PathAudience | None,
        Field(description="Who the path is for: beginner, intermediate or advanced. Optional."),
    ] = None
    hours: Annotated[
        AiPathHours | None,
        Field(
            description="Estimated hours for the whole path at each depth {essentials, "
            "practitioner, mastery}, each 1..2000 and not smaller at a deeper depth. Optional."
        ),
    ] = None
    cover_url: Annotated[
        CoverUrl | None,
        Field(
            description="Cover image: an https address on the site's media host. Optional; "
            "leave it out when unsure."
        ),
    ] = None
    links: Annotated[
        list[PathLinkEdit],
        Field(
            max_length=MAX_LINKS,
            default_factory=list,
            description="Community links of the path, 0..10 {kind, label {ar, en}, url}; https, "
            "and the host must fit the kind (for example github needs github.com).",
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
