"""The two MCP tools, `list_fields` and `create_path`, and how each runs (ADR 0017).

Each tool calls the same service as its REST route (`fields_service`, `create_service`), so a
tool and its route never differ. The `create_path` input schema is the JSON schema of the REST
body model, so the two never drift. A refusal by the tool (invalid arguments, a business rule)
is returned as data with `is_error`, never raised: the model reads it and corrects itself.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy.orm import Session

from app.ai_paths import audit, create_service, fields_service
from app.ai_paths.auth import AiCaller
from app.ai_paths.create_schemas import AiPathCreateBody
from app.core.errors import ApiError, validation_fields
from app.core.pagination import PageParams

JsonObject = dict[str, Any]

LIST_FIELDS_PAGE = PageParams(limit=100, offset=0)
RETRY_HINT = " Nothing was created. Fix the values named in `fields` and call the tool again."

LIST_FIELDS_DESCRIPTION = (
    "List the fields (subject areas such as web development or data science) a learning path "
    "can belong to. Call this first: the `field` argument of create_path must be the `slug` of "
    "one item returned here. Takes no arguments. Returns {items: [{slug, name: {ar, en}}], "
    "total, limit, offset} in the site's own order."
)

CREATE_PATH_DESCRIPTION = (
    "Create ONE whole learning path as a DRAFT on the Tadrij learning-roadmaps site, with its "
    "topics, levels, summaries, hours, checklists and resource links, in a single call. "
    "The path is saved as a draft owned by the admin who issued your token. It is NOT public: "
    "an admin reviews it in the path editor and publishes it; you cannot publish, edit, delete "
    "or set status, owner, audience, cover or path hours, and keys you invent are refused. "
    "Call list_fields first for a valid `field` slug.\n"
    "Shape: {title, summary, field, topics[1..30]}. EVERY text is an object {ar, en}: Arabic "
    "and English are both required (write real Arabic, not a copy of the English). Limits per "
    "language: path title 1..120, path summary 1..400, topic title 1..120, level summary "
    "1..300, checklist item 1..200, resource title 1..160, resource meta 1..160, about 1..500, "
    "step 1..200, done_when and tip 1..300, link label 1..80. Texts are trimmed; titles, "
    "checklist items and steps are one line.\n"
    "Topics are the route, in order. Each has a `ref` (your own short name, lowercase letters, "
    "digits, - and _, 1..32 characters, unique in the call), a `kind` (topic, fork or "
    "milestone; default topic) and `comes_after`: the `ref` of an EARLIER item in the same "
    "list, or null for the FIRST item only (every other item must name one; a forward "
    "reference is refused). A fork (a choice between branches) or milestone (a checkpoint) "
    "has no levels and must come after a plain topic, never after another fork or milestone; "
    "at most one fork or milestone can sit on the same step of the route. Several items may "
    "come after the same item to make parallel branches.\n"
    "A topic has 0..3 `levels`: the first entry is depth 1 (beginner), the second depth 2, the "
    "third depth 3 (deep). Each level is {summary, hours 1..500 (whole hours), checklist "
    "(0..10 items), resources (0..8)}; at most 150 resources in the whole call.\n"
    "A resource is {kind: video|article|book|project, title, url, and optional meta, about, "
    "steps (0..10), links (0..5 of {label, url}), done_when, tip}. `url` and link urls must be "
    "https, public host names (no IP addresses, no user:password, at most 2048 characters); a "
    "project has no `url`. meta, about, done_when and tip must have both ar and en, or be "
    "omitted. Use only real addresses you are sure of; do not invent links.\n"
    'On success returns {path: {slug, title, status: "draft"}, topics: [{ref, slug}], '
    "editor_url}; give editor_url to the admin. On refusal nothing is saved: the result has "
    "isError true and {code, message, fields}, where `fields` maps a position in your call "
    "(for example topics.2.levels.0.resources.1.url) to a reason such as invalid_url, "
    "too_long or missing; fix those values and call again."
)


@dataclass(frozen=True)
class ToolContext:
    """What a tool may use: the request's database session, the token's caller, the base URL
    and the write limit check (429 `rate_limited`, bound to the request by the router)."""

    session: Session
    caller: AiCaller
    public_base_url: str
    limit_write: Callable[[], None]


@dataclass(frozen=True)
class ToolOutput:
    """A tool's answer as JSON data; `is_error` marks a refusal the model can correct."""

    data: JsonObject
    is_error: bool = False


Handler = Callable[[ToolContext, JsonObject], BaseModel]


@dataclass(frozen=True)
class Tool:
    """A tool's name, what a model reads about it, its input schema and its handler."""

    name: audit.Tool
    title: str
    description: str
    input_schema: JsonObject
    read_only: bool
    handler: Handler

    def descriptor(self) -> JsonObject:
        """The entry of `tools/list`."""
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": {
                "readOnlyHint": self.read_only,
                "destructiveHint": False,
                "idempotentHint": self.read_only,
                "openWorldHint": False,
            },
        }

    def run(self, ctx: ToolContext, arguments: JsonObject) -> ToolOutput:
        """Run the handler. A refusal (404 path or item not found, 409 rule, 422 validation)
        becomes an error output; anything else (a bug, a database failure) propagates."""
        try:
            return ToolOutput(self.handler(ctx, arguments).model_dump(mode="json"))
        except ApiError as error:
            if error.status not in (404, 409, 422):
                raise
            hint = RETRY_HINT if self.name == "create_path" else ""
            data = {"code": error.code, "message": error.message + hint, "fields": error.fields}
            return ToolOutput(data, is_error=True)


class NoArguments(BaseModel):
    """`list_fields` takes none: any key is refused."""

    model_config = ConfigDict(extra="forbid")


def _validated[M: BaseModel](
    model: type[M], ctx: ToolContext, tool: audit.Tool, arguments: JsonObject
) -> M:
    """The arguments as `model`, or a 422 `validation_error` (audited `rejected`) with the
    same `fields` keys and reasons as the REST route."""
    try:
        return model.model_validate(arguments)
    except ValidationError as error:
        audit.record_call(ctx.session, ctx.caller.token_id, tool, "rejected")
        raise ApiError(
            422, "validation_error", "Some fields are invalid.", validation_fields(error.errors())
        ) from error


def _list_fields(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    _validated(NoArguments, ctx, "list_fields", arguments)
    page = fields_service.list_fields(ctx.session, LIST_FIELDS_PAGE)
    audit.record_call(ctx.session, ctx.caller.token_id, "list_fields", "listed")
    return page


def _create_path(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    body = _validated(AiPathCreateBody, ctx, "create_path", arguments)
    return create_service.create_path(ctx.session, ctx.caller, body, ctx.public_base_url)


_LIST_FIELDS = Tool(
    name="list_fields",
    title="List fields",
    description=LIST_FIELDS_DESCRIPTION,
    input_schema={"type": "object", "properties": {}, "additionalProperties": False},
    read_only=True,
    handler=_list_fields,
)
_CREATE_PATH = Tool(
    name="create_path",
    title="Create a draft learning path",
    description=CREATE_PATH_DESCRIPTION,
    input_schema=AiPathCreateBody.model_json_schema(),
    read_only=False,
    handler=_create_path,
)

TOOLS: dict[str, Tool] = {tool.name: tool for tool in (_LIST_FIELDS, _CREATE_PATH)}


def tool_descriptors(allowed: Callable[[audit.Tool], bool]) -> list[JsonObject]:
    """The `tools/list` entries of the tools `allowed` accepts, `list_fields` first."""
    return [tool.descriptor() for tool in TOOLS.values() if allowed(tool.name)]
