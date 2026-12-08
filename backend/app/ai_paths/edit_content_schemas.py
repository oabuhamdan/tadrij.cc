"""Path parameters of the content edit routes, shared by REST and the MCP tools (spec feature 7).

The bodies are the path editor's own (`CreateTopicBody`, `UpdateTopicBody`, `LevelBody`,
`ResourceBody`); this module only names what identifies the target: the path `slug`, the
`topic` slug, the `depth` and the resource `id`, exactly as `get_path` returns them. An MCP
tool's input is its body plus these, so a route and its tool validate the same way.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.path_editor.topics_schemas import MAX_SLUG_LENGTH

MAX_PATH_SLUG = 256  # longer than any slug: a malformed one is a 404 in `scopes.reach`
MAX_RESOURCE_ID = 2**31 - 1

PathSlug = Annotated[str, StringConstraints(min_length=1, max_length=MAX_PATH_SLUG)]
TopicSlug = Annotated[str, StringConstraints(min_length=1, max_length=MAX_SLUG_LENGTH)]
Depth = Annotated[int, Field(ge=1, le=3)]
ResourceId = Annotated[int, Field(ge=1, le=MAX_RESOURCE_ID)]


class PathArgs(BaseModel):
    """Arguments naming a path."""

    model_config = ConfigDict(extra="forbid")

    slug: Annotated[PathSlug, Field(description="The path's slug (from list_paths).")]


class TopicArgs(PathArgs):
    """Arguments naming a topic, fork or milestone of a path."""

    topic: Annotated[TopicSlug, Field(description="The topic's slug, as get_path returns it.")]


class LevelArgs(TopicArgs):
    """Arguments naming a level (depth) of a topic."""

    depth: Annotated[Depth, Field(description="1 beginner, 2 practitioner, 3 deep.")]


class ResourceArgs(LevelArgs):
    """Arguments naming one resource of a level."""

    id: Annotated[ResourceId, Field(description="The resource's `id`, as get_path returns it.")]


class Deleted(BaseModel):
    """What a delete tool returns over MCP (the REST route answers 204): the target removed."""

    model_config = ConfigDict(extra="forbid")

    deleted: str
