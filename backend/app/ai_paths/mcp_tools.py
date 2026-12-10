"""The MCP tools (list_fields, create_path, the read tools) and how each runs (ADR 0017, 0018).

Each tool calls the same service as its REST route (`fields_service`, `create_service`), so a
tool and its route never differ. The `create_path` input schema is the JSON schema of the REST
body model, so the two never drift. A refusal by the tool (invalid arguments, a business rule)
is returned as data with `is_error`, never raised: the model reads it and corrects itself.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from app.admin_paths.schemas import MAX_SUMMARY, MAX_TITLE
from app.admin_paths.update_service import MAX_HOURS as MAX_PATH_HOURS
from app.ai_paths import (
    audit,
    create_service,
    edit_content_service,
    edit_path_service,
    fields_service,
    read_service,
    status_service,
)
from app.ai_paths.auth import AiCaller
from app.ai_paths.create_schemas import (
    MAX_LEVELS,
    MAX_REF,
    MAX_RESOURCES_PER_CALL,
    MAX_RESOURCES_PER_LEVEL,
    MAX_TOPICS,
    AiPathCreateBody,
)
from app.ai_paths.edit_content_schemas import (
    AiPositionBody,
    LevelArgs,
    PathArgs,
    ResourceArgs,
    TopicArgs,
)
from app.ai_paths.edit_schemas import AiPathStatusBody, AiPathUpdateBody
from app.ai_paths.read_schemas import (
    DEFAULT_PATHS_LIMIT,
    MAX_OWNERS_LIMIT,
    Offset,
    OwnersLimit,
    PathsLimit,
    ReadStatus,
)
from app.core.errors import ApiError, validation_fields
from app.core.media import MAX_URL_LENGTH
from app.core.pagination import PageParams
from app.path_editor.layout import MAX_NODES
from app.path_editor.levels_schemas import (
    MAX_ABOUT,
    MAX_CHECKLIST,
    MAX_CHECKLIST_ITEM,
    MAX_DONE_WHEN,
    MAX_LEVEL_SUMMARY,
    MAX_LINK_LABEL,
    MAX_META,
    MAX_RESOURCE_LINKS,
    MAX_RESOURCE_TITLE,
    MAX_STEP,
    MAX_STEPS,
    MAX_TIP,
    LevelBody,
    ResourceBody,
)
from app.path_editor.levels_schemas import (
    MAX_HOURS as MAX_LEVEL_HOURS,
)
from app.path_editor.links_schemas import MAX_LABEL_LENGTH, MAX_LINKS, PathLinksBody
from app.path_editor.resources_service import MAX_RESOURCES
from app.path_editor.topics_schemas import MAX_TITLE_LENGTH, CreateTopicBody, UpdateTopicBody
from app.roadmap_map.models import MAX_COORDINATE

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
    "an admin reviews it in the path editor and publishes it; you cannot set status, owner or "
    "review date here, and keys you invent are refused. "
    "Call list_fields first for a valid `field` slug; if none fits exactly, choose the closest "
    "one, never invent a slug.\n"
    "Shape: {title, summary, field, topics[1.."
    f"{MAX_TOPICS}"
    "], and optionally audience, hours, cover_url, links}. EVERY text is an object {ar, en}: "
    "Arabic and English are both required (write real Arabic, not a copy of the English). "
    f"Limits per language: path title 1..{MAX_TITLE}, path summary 1..{MAX_SUMMARY}, topic "
    f"title 1..{MAX_TITLE_LENGTH}, level summary 1..{MAX_LEVEL_SUMMARY}, checklist item "
    f"1..{MAX_CHECKLIST_ITEM}, resource title 1..{MAX_RESOURCE_TITLE}, resource meta "
    f"1..{MAX_META}, about 1..{MAX_ABOUT}, step 1..{MAX_STEP}, done_when 1..{MAX_DONE_WHEN}, "
    f"tip 1..{MAX_TIP}, link label 1..{MAX_LINK_LABEL}. Texts are trimmed; titles, "
    "checklist items and steps are one line.\n"
    "Optional path fields: `audience` (beginner, intermediate or advanced); `hours` "
    f"{{essentials, practitioner, mastery}}, whole hours 1..{MAX_PATH_HOURS}, never smaller at a "
    "deeper depth; `cover_url` (https address on the site's media host); `links` "
    f"(0..{MAX_LINKS} community links {{kind, label {{ar, en}}, url}}, https, and the host must "
    "fit the kind). A path needs an audience and hours before an admin can make it live, so "
    "give them when you can.\n"
    "Topics are the route, in order. Each has a `ref` (your own short name, lowercase letters, "
    f"digits, - and _, 1..{MAX_REF} characters, unique in the call), a `kind` (topic, fork or "
    "milestone; default topic) and `comes_after`: the `ref` of an EARLIER item in the same "
    "list, or null for the FIRST item only (every other item must name one; a forward "
    "reference is refused). A fork (a choice between branches) or milestone (a checkpoint) "
    "has no levels and must come after a plain topic, never after another fork or milestone; "
    "at most one fork or milestone can sit on the same step of the route. Several items may "
    "come after the same item to make parallel branches.\n"
    f"A topic has 0..{MAX_LEVELS} `levels`: the first entry is depth 1 (beginner), the second "
    "depth 2, the third depth 3 (deep). Each level is {summary, "
    f"hours 1..{MAX_LEVEL_HOURS} (whole hours), checklist (0..{MAX_CHECKLIST} items), resources "
    f"(0..{MAX_RESOURCES_PER_LEVEL})}}; at most {MAX_RESOURCES_PER_CALL} resources in the "
    "whole call.\n"
    "A resource is {kind: video|article|book|project, title, url, and optional language "
    "(ar default, or en for English-only material), meta, about, "
    f"steps (0..{MAX_STEPS}), links (0..{MAX_RESOURCE_LINKS} of {{label, url}}), done_when, "
    "tip}. `meta` is the duration or format shown beside the resource title, for example "
    "`2 h` or `Self-paced`; it is not a description (use `about`). `url` and link urls must be "
    f"https, public host names (no IP addresses, no user:password, at most {MAX_URL_LENGTH} "
    "characters); a project has no `url`. The same `url` may be used by several resources, "
    "levels or topics: there is no uniqueness rule. meta, about, done_when and tip must have "
    "both ar and en, or be omitted. Use only real addresses you are sure of; do not invent "
    "links.\n"
    'On success returns {path: {slug, title, status: "draft"}, topics: [{ref, slug}], '
    "editor_url}; give editor_url to the admin. On refusal nothing is saved: the result has "
    "isError true and {code, message, fields}, where `fields` maps a position in your call "
    "(for example topics.2.levels.0.resources.1.url) to a reason such as invalid_url, "
    "too_long or missing; fix those values and call again."
)


LIST_OWNERS_DESCRIPTION = (
    "List the trainer profiles that can own a learning path (owners and backup owners), as "
    "{items: [{slug, name: {ar, en}}], total, limit, offset} in the admin's order. The `slug` "
    "is what an owner or backup owner is named by. Optional arguments: limit 1..100 (default "
    "100) and offset 0..10000. Read-only; needs no scope beyond a valid token."
)

LIST_PATHS_DESCRIPTION = (
    "List the learning paths this token can reach, as {items: [{slug, title: {ar, en}, status, "
    "field: {slug, name}, created_by_ai, topics, go_live: {ready, missing}}], total, limit, "
    "offset}, ordered by the site's catalogue order (display order, then slug). A token without "
    "the paths:all scope reaches only the paths a model created (created_by_ai true); with "
    "paths:all it reaches every path, including live paths made by people. `status` is draft, "
    "coming_soon or live (optional filter); `topics` counts topics, not forks or milestones; "
    "`go_live.missing` lists what a path still needs before it can be live (owner, audience, "
    "hours). Arguments: status, limit 1..50 (default 20), offset 0..10000. Read-only. Call "
    "get_path with an item's `slug` to see the whole path."
)

GET_PATH_DESCRIPTION = (
    "Read ONE whole learning path by its `slug` (from list_paths or create_path): {slug, title, "
    "summary, status, field, audience, hours {essentials, practitioner, mastery}, cover_url, "
    "owner and backup_owner {slug, name}, last_reviewed_on, created_by_ai, go_live {ready, "
    "missing, advice}, links, topics, editor_url}. Every text is {ar, en}. `go_live.missing` "
    "(owner, audience, hours) is what stops the path from being live; `advice` is only "
    "optional hints. `links` are the path's community links {kind, label, url}. `topics` are "
    "in route order; each has `slug`, `kind` (topic, fork or milestone), `title`, "
    "`comes_after` (the SLUGS of the topics it follows), `from_depth`, `map_x`/`map_y` (the "
    "base map position) and `positions` (the "
    "per-depth map overrides [{depth, map_x, map_y}], empty when the base position applies at "
    "every depth; change them with put_position) and `levels`: for a topic always three "
    "entries, depth 1 to 3, each {depth, offered, state, summary, hours, "
    "checklist, resources}; a depth that is not offered has offered false and nothing in it. "
    "A resource carries its `id`, kind, language, title, url, meta, about, steps, links, "
    "done_when and tip. Topic `slug` values are what the editing tools take as `topic` and "
    "`comes_after`. "
    "A path outside this token's reach, or an unknown slug, is the same error `path_not_found`. "
    "Read-only; use it before changing a path."
)


UPDATE_PATH_DESCRIPTION = (
    "Change the path-level fields of ONE learning path, by its `slug` (from list_paths or "
    "create_path), without touching its topics. Send `slug` and only the fields to change; "
    "the others stay. Fields: `title` {ar, en} 1.."
    f"{MAX_TITLE} each; `summary` {{ar, en}} 1..{MAX_SUMMARY} each; `field` (the `slug` of an "
    "item of list_fields); `audience` (beginner, intermediate or advanced); `hours` "
    f"{{essentials, practitioner, mastery}}, whole hours 1..{MAX_PATH_HOURS}, never smaller at "
    "a deeper depth; `cover_url` (https address on the site's media host, null removes it); "
    "`owner` and `backup_owner` (a `slug` from list_owners, null removes it; a backup owner "
    "needs an owner and cannot be the owner); `reviewed_on` (YYYY-MM-DD, from 2020 up to "
    "today). title, summary, field, audience, hours and reviewed_on cannot be null. The "
    "path's address (slug) never changes, and you cannot change its status here (use "
    "set_path_status); unknown keys are refused. A live path must keep an owner, an audience "
    "and hours: removing the owner of a live path is refused with `path_incomplete` and "
    "nothing changes. Needs the paths:edit scope; a path outside your reach is "
    "`path_not_found`. Returns the path's fields as get_path does, without topics. On "
    "refusal nothing is changed: the result has isError true and {code, message, fields}."
)

SET_PATH_LINKS_DESCRIPTION = (
    "REPLACE all the community links of ONE learning path, by its `slug`: the list you send "
    f"becomes the whole list, in that order (0..{MAX_LINKS} links; an empty list removes them "
    "all). Read the current ones with get_path first and send the ones to keep. Each link is "
    "{kind: discord|telegram|whatsapp|github|youtube|link, label {ar, en} "
    f"1..{MAX_LABEL_LENGTH} each, url}}. "
    "The `url` must be https, a public host name (no IP address, no "
    f"user:password, at most {MAX_URL_LENGTH} characters) and its host must fit the kind "
    "(for example github needs github.com; `link` accepts any host). Needs the paths:edit "
    "scope; a path outside your reach is `path_not_found`. Returns {links} in order. On "
    "refusal nothing is changed: the result has isError true and `fields` maps the position "
    "(for example links.2.url) to invalid_url or link_host_mismatch."
)


SET_PATH_STATUS_DESCRIPTION = (
    "Set the status of ONE learning path, by its `slug`, to `draft`, `coming_soon` or `live`. "
    "`live` MAKES THE PATH PUBLIC at once: it appears in the catalogue, the sitemap and search "
    "engines, and students can follow it. A live path needs an owner, an audience and hours; "
    "otherwise nothing changes and the result has isError true, code `path_incomplete` and "
    "`fields` naming each missing item (`owner`, `audience`, `hours`): fix them with "
    "update_path (list_owners gives owner slugs) and call again. `coming_soon` lists the path "
    "as not open yet. `draft` TAKES THE PATH OFF THE SITE (there is no archived status); "
    "students' progress is kept. Setting the status the path already has changes nothing. "
    "Send `slug` and `status`. Needs the paths:publish scope; a path outside your reach is "
    "`path_not_found` (a token without paths:all reaches only paths made by a model). Returns "
    "{slug, status, previous_status, go_live: {ready, missing, advice}}. Only set `live` when "
    "the admin asked you to publish."
)

_IDS = (
    "Name the path by its `slug` (from list_paths or create_path) and the topic by its `slug` "
    "(from get_path or create_path), never by a position; levels are named by `depth` (1 "
    "beginner, 2 practitioner, 3 deep) and a resource by its `id` (from get_path). A topic or "
    "resource of another path is `topic_not_found` or `resource_not_found`. Needs the "
    "paths:edit scope; a path outside your reach is `path_not_found`. On refusal nothing is "
    "changed: the result has isError true and {code, message, fields}. "
)
_DESTRUCTIVE = "DESTRUCTIVE and permanent: there is no undo. "
_GUARDS = (
    "It is refused with 409 when learners have progress or students have open contributions "
    "on it (`topic_has_progress`, `topic_has_contributions`, `level_has_progress`, "
    "`level_has_contributions`). "
)

CREATE_TOPIC_DESCRIPTION = (
    "Add ONE topic, fork or milestone to an existing learning path. Send `slug` (the path), "
    "`kind` (topic, fork or milestone), `title` {ar, en} each 1.."
    f"{MAX_TITLE_LENGTH} (one line) and `comes_after`: the `slug` of the topic it follows, or "
    "null only for the FIRST item of an empty path. Existing items never move. A fork or "
    "milestone has no levels and must come after a plain topic, never after another fork or "
    "milestone (`parent_must_be_topic`); a missing parent is `needs_parent`, a full step is "
    f"`step_full`, and a path has at most {MAX_NODES} items (`too_many_topics`). Returns the new "
    "node {slug, kind, title, comes_after, ...}; its `slug` is what you use next, for example "
    "in put_level. " + _IDS
)
UPDATE_TOPIC_DESCRIPTION = (
    "Rename, move (reorder) or change the depth of ONE topic. Send `slug`, `topic` and at "
    "least one of: `title` {ar, en} each 1.."
    f"{MAX_TITLE_LENGTH}; `comes_after` (the `slug` of the topic it should follow, or null to "
    "make it the first item; it REPLACES what it followed, and the steps of the path are "
    "renumbered; a move that makes a loop is `would_cycle`); `from_depth` (1..3: the first "
    "depth the topic appears at; only a plain topic can have more than 1). Omitted keys stay. "
    "The topic's slug never changes. Returns every node of the path in route order. " + _IDS
)
DELETE_TOPIC_DESCRIPTION = (
    _DESTRUCTIVE
    + "Delete ONE topic, fork or milestone with all its levels, checklist and resources. Send "
    "`slug` and `topic`. Nothing may come after it: re-parent or delete the topics that "
    "follow first (`topic_has_followers`). " + _GUARDS + "Returns {deleted}. " + _IDS
)
PUT_LEVEL_DESCRIPTION = (
    "Offer ONE level of a topic, or replace it if it exists. Send `slug`, `topic`, `depth` "
    f"(1..3) and `summary` {{ar, en}} 1..{MAX_LEVEL_SUMMARY} each, `hours` 1..{MAX_LEVEL_HOURS} "
    f"(whole hours) and `checklist` (0..{MAX_CHECKLIST} items {{ar, en}} 1..{MAX_CHECKLIST_ITEM} "
    "each, one line): the checklist you send REPLACES the whole list, so read get_path first "
    "and send the items to keep. Resources of the level are not touched. Levels are a "
    "prefix: offer depth 1 before 2 and 2 before 3 (`level_order`). A fork or milestone has no "
    "levels (`no_levels`). Returns the level as get_path shows it. " + _IDS
)
DELETE_LEVEL_DESCRIPTION = (
    _DESTRUCTIVE
    + "Turn ONE level of a topic off, with its checklist and resources. Send `slug`, `topic` "
    "and `depth`. A deeper level must be turned off first (`level_order`). "
    + _GUARDS
    + "Returns {deleted}. "
    + _IDS
)
PUT_POSITION_DESCRIPTION = (
    "Move ONE topic on the roadmap map at ONE depth, or clear that depth. Every topic has a "
    "base position; a depth can override it so the map changes with the depth. Send `slug`, "
    f"`topic`, `depth` (1..3) and `map_x`, `map_y` (whole numbers 0..{MAX_COORDINATE}), or "
    "both null to clear the depth so the base position applies again (clearing a depth with no "
    "override is not an error). Send both numbers or both null, never one. Other depths are "
    "not touched. Returns every position of the node as the editor shows it. " + _IDS
)
_RESOURCE_SHAPE = (
    "A resource is {kind: video|article|book|project, title {ar, en} "
    f"1..{MAX_RESOURCE_TITLE}, url, and optional language (`ar` default, or `en` when the "
    "material exists only in English; a project is always `ar`), meta, about, "
    f"steps (0..{MAX_STEPS}), links "
    f"(0..{MAX_RESOURCE_LINKS} of {{label, url}}), done_when, tip}}. `meta` is the duration or "
    "format shown beside the title, for example `2 h` or `Self-paced`; it is not a "
    f"description (use `about`, 1..{MAX_ABOUT}). `url` and link urls must be https, public host "
    f"names (no IP addresses, no user:password, at most {MAX_URL_LENGTH} characters; "
    "`invalid_url`); a project has no `url` (`url_not_allowed`). The same `url` may be used by "
    "several resources, levels or topics. meta, about, done_when and tip need both ar and en, "
    "or be omitted (`both_languages`). Use only real addresses you are sure of. "
)
CREATE_RESOURCE_DESCRIPTION = (
    "Append ONE resource to an offered level of a topic. Send `slug`, `topic`, `depth` and the "
    "resource. " + _RESOURCE_SHAPE + f"A level has at most {MAX_RESOURCES} resources "
    "(`too_many_resources`); the level must be offered first (`level_not_offered`; use "
    "put_level). There is no reorder: to change the order, delete and recreate. Returns the "
    "resource with its `id`. " + _IDS
)
REPLACE_RESOURCE_DESCRIPTION = (
    "Replace ONE resource of a level completely: every field, step and link you omit is "
    "cleared (an omitted `language` becomes `ar`, so send `en` again to keep it). Send `slug`, "
    "`topic`, `depth`, `id` and the whole resource. "
    + _RESOURCE_SHAPE
    + "Its `id` and place in the level stay. Returns the resource. "
    + _IDS
)
DELETE_RESOURCE_DESCRIPTION = (
    _DESTRUCTIVE
    + "Remove ONE resource from a level; the later ones move up. Send `slug`, `topic`, "
    "`depth` and `id`. Returns {deleted}. " + _IDS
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
    destructive: bool = False

    def descriptor(self) -> JsonObject:
        """The entry of `tools/list`."""
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": {
                "readOnlyHint": self.read_only,
                "destructiveHint": self.destructive,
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


class ListOwnersArguments(BaseModel):
    """Arguments of `list_owners`: one page, like the REST query."""

    model_config = ConfigDict(extra="forbid")

    limit: OwnersLimit = MAX_OWNERS_LIMIT
    offset: Offset = 0


class ListPathsArguments(BaseModel):
    """Arguments of `list_paths`: an optional status and one page, like the REST query."""

    model_config = ConfigDict(extra="forbid")

    status: ReadStatus | None = None
    limit: PathsLimit = DEFAULT_PATHS_LIMIT
    offset: Offset = 0


class GetPathArguments(BaseModel):
    """Arguments of `get_path`: the path's slug."""

    model_config = ConfigDict(extra="forbid")

    slug: str = Field(min_length=1, description="The path's slug.")


def _list_owners(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    args = _validated(ListOwnersArguments, ctx, "list_owners", arguments)
    return read_service.list_owners(ctx.session, ctx.caller, PageParams(args.limit, args.offset))


def _list_paths(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    args = _validated(ListPathsArguments, ctx, "list_paths", arguments)
    page = PageParams(args.limit, args.offset)
    return read_service.list_paths(ctx.session, ctx.caller, page, args.status)


def _get_path(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    args = _validated(GetPathArguments, ctx, "get_path", arguments)
    return read_service.get_path(ctx.session, ctx.caller, args.slug, ctx.public_base_url)


def _create_path(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    body = _validated(AiPathCreateBody, ctx, "create_path", arguments)
    return create_service.create_path(ctx.session, ctx.caller, body, ctx.public_base_url)


def _slug_and_rest(
    ctx: ToolContext, tool: audit.Tool, arguments: JsonObject
) -> tuple[str, JsonObject]:
    """The path `slug` of an edit tool's arguments and the other arguments; a missing or
    non-text slug is a 422 (audited `rejected`) like any invalid argument."""
    rest = dict(arguments)
    slug = rest.pop("slug", None)
    if not isinstance(slug, str) or not slug:
        audit.record_call(ctx.session, ctx.caller.token_id, tool, "rejected")
        raise ApiError(422, "validation_error", "Some fields are invalid.", {"slug": "missing"})
    return slug, rest


def _update_path(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    slug, rest = _slug_and_rest(ctx, "update_path", arguments)
    body = _validated(AiPathUpdateBody, ctx, "update_path", rest)
    return edit_path_service.update_path(ctx.session, ctx.caller, slug, body)


def _set_path_links(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    slug, rest = _slug_and_rest(ctx, "set_path_links", arguments)
    body = _validated(PathLinksBody, ctx, "set_path_links", rest)
    return edit_path_service.set_path_links(ctx.session, ctx.caller, slug, body)


def _set_path_status(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    slug, rest = _slug_and_rest(ctx, "set_path_status", arguments)
    body = _validated(AiPathStatusBody, ctx, "set_path_status", rest)
    return status_service.set_path_status(ctx.session, ctx.caller, slug, body)


def _split_arguments[A: BaseModel](
    ctx: ToolContext, tool: audit.Tool, arguments: JsonObject, names: type[A]
) -> tuple[A, JsonObject]:
    """The arguments naming the target (`slug`, `topic`, `depth`, `id`) as `names`, and the rest
    (the editor's body). A bad or missing name is a 422 (audited `rejected`) like the REST path
    parameters."""
    keys = names.model_fields.keys()
    named = _validated(names, ctx, tool, {k: v for k, v in arguments.items() if k in keys})
    return named, {k: v for k, v in arguments.items() if k not in keys}


def _create_topic(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    path, rest = _split_arguments(ctx, "create_topic", arguments, PathArgs)
    body = _validated(CreateTopicBody, ctx, "create_topic", rest)
    return edit_content_service.create_topic(ctx.session, ctx.caller, path.slug, body)


def _update_topic(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named, rest = _split_arguments(ctx, "update_topic", arguments, TopicArgs)
    body = _validated(UpdateTopicBody, ctx, "update_topic", rest)
    return edit_content_service.update_topic(ctx.session, ctx.caller, named.slug, named.topic, body)


def _delete_topic(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named = _validated(TopicArgs, ctx, "delete_topic", arguments)
    return edit_content_service.delete_topic(ctx.session, ctx.caller, named.slug, named.topic)


def _put_level(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named, rest = _split_arguments(ctx, "put_level", arguments, LevelArgs)
    body = _validated(LevelBody, ctx, "put_level", rest)
    return edit_content_service.put_level(
        ctx.session, ctx.caller, named.slug, named.topic, named.depth, body
    )


def _delete_level(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named = _validated(LevelArgs, ctx, "delete_level", arguments)
    return edit_content_service.delete_level(
        ctx.session, ctx.caller, named.slug, named.topic, named.depth
    )


def _put_position(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named, rest = _split_arguments(ctx, "put_position", arguments, LevelArgs)
    body = _validated(AiPositionBody, ctx, "put_position", rest)
    return edit_content_service.put_position(
        ctx.session, ctx.caller, named.slug, named.topic, named.depth, body
    )


def _create_resource(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named, rest = _split_arguments(ctx, "create_resource", arguments, LevelArgs)
    body = _validated(ResourceBody, ctx, "create_resource", rest)
    return edit_content_service.create_resource(
        ctx.session, ctx.caller, named.slug, named.topic, named.depth, body
    )


def _replace_resource(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named, rest = _split_arguments(ctx, "replace_resource", arguments, ResourceArgs)
    body = _validated(ResourceBody, ctx, "replace_resource", rest)
    return edit_content_service.replace_resource(
        ctx.session, ctx.caller, named.slug, named.topic, named.depth, named.id, body
    )


def _delete_resource(ctx: ToolContext, arguments: JsonObject) -> BaseModel:
    named = _validated(ResourceArgs, ctx, "delete_resource", arguments)
    return edit_content_service.delete_resource(
        ctx.session, ctx.caller, named.slug, named.topic, named.depth, named.id
    )


def _with_slug(body_schema: JsonObject) -> JsonObject:
    """The REST body's JSON schema with the path `slug` as the one required property, so the
    tool's input is the route's body plus the path it applies to."""
    slug = {"type": "string", "minLength": 1, "description": "The path's slug."}
    return {
        **body_schema,
        "properties": {"slug": slug, **body_schema["properties"]},
        "required": ["slug"],
    }


def _with_names(names: type[BaseModel], body: type[BaseModel] | None = None) -> JsonObject:
    """The input schema of a content tool: the `names` (slug, topic, depth, id) plus the REST
    body's schema, so a tool is its route's body plus what the URL carries."""
    schema = names.model_json_schema()
    if body is None:
        return schema
    body_schema = body.model_json_schema()
    return {
        **body_schema,
        "properties": {**schema["properties"], **body_schema["properties"]},
        "required": [*schema["required"], *body_schema.get("required", [])],
    }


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

_LIST_OWNERS = Tool(
    name="list_owners",
    title="List owners",
    description=LIST_OWNERS_DESCRIPTION,
    input_schema=ListOwnersArguments.model_json_schema(),
    read_only=True,
    handler=_list_owners,
)
_LIST_PATHS = Tool(
    name="list_paths",
    title="List learning paths",
    description=LIST_PATHS_DESCRIPTION,
    input_schema=ListPathsArguments.model_json_schema(),
    read_only=True,
    handler=_list_paths,
)
_GET_PATH = Tool(
    name="get_path",
    title="Read a whole learning path",
    description=GET_PATH_DESCRIPTION,
    input_schema=GetPathArguments.model_json_schema(),
    read_only=True,
    handler=_get_path,
)

_UPDATE_PATH = Tool(
    name="update_path",
    title="Change a path's fields",
    description=UPDATE_PATH_DESCRIPTION,
    input_schema=_with_slug(AiPathUpdateBody.model_json_schema()),
    read_only=False,
    handler=_update_path,
)
_SET_PATH_LINKS = Tool(
    name="set_path_links",
    title="Replace a path's links",
    description=SET_PATH_LINKS_DESCRIPTION,
    input_schema=_with_slug(PathLinksBody.model_json_schema()),
    read_only=False,
    handler=_set_path_links,
)
_SET_PATH_STATUS = Tool(
    name="set_path_status",
    title="Set a path's status",
    description=SET_PATH_STATUS_DESCRIPTION,
    input_schema={
        **_with_slug(AiPathStatusBody.model_json_schema()),
        "required": ["slug", "status"],
    },
    read_only=False,
    handler=_set_path_status,
    destructive=True,
)


def _edit_tool(
    name: audit.Tool,
    title: str,
    description: str,
    names: type[BaseModel],
    body: type[BaseModel] | None,
    handler: Handler,
    *,
    destructive: bool = False,
) -> Tool:
    return Tool(
        name=name,
        title=title,
        description=description,
        input_schema=_with_names(names, body),
        read_only=False,
        handler=handler,
        destructive=destructive,
    )


_CONTENT_TOOLS = (
    _edit_tool(
        "create_topic",
        "Add a topic",
        CREATE_TOPIC_DESCRIPTION,
        PathArgs,
        CreateTopicBody,
        _create_topic,
    ),
    _edit_tool(
        "update_topic",
        "Rename or move a topic",
        UPDATE_TOPIC_DESCRIPTION,
        TopicArgs,
        UpdateTopicBody,
        _update_topic,
    ),
    _edit_tool(
        "delete_topic",
        "Delete a topic",
        DELETE_TOPIC_DESCRIPTION,
        TopicArgs,
        None,
        _delete_topic,
        destructive=True,
    ),
    _edit_tool(
        "put_level",
        "Offer or replace a level",
        PUT_LEVEL_DESCRIPTION,
        LevelArgs,
        LevelBody,
        _put_level,
    ),
    _edit_tool(
        "delete_level",
        "Turn a level off",
        DELETE_LEVEL_DESCRIPTION,
        LevelArgs,
        None,
        _delete_level,
        destructive=True,
    ),
    _edit_tool(
        "put_position",
        "Move a topic at one depth",
        PUT_POSITION_DESCRIPTION,
        LevelArgs,
        AiPositionBody,
        _put_position,
    ),
    _edit_tool(
        "create_resource",
        "Add a resource",
        CREATE_RESOURCE_DESCRIPTION,
        LevelArgs,
        ResourceBody,
        _create_resource,
    ),
    _edit_tool(
        "replace_resource",
        "Replace a resource",
        REPLACE_RESOURCE_DESCRIPTION,
        ResourceArgs,
        ResourceBody,
        _replace_resource,
    ),
    _edit_tool(
        "delete_resource",
        "Delete a resource",
        DELETE_RESOURCE_DESCRIPTION,
        ResourceArgs,
        None,
        _delete_resource,
        destructive=True,
    ),
)

TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        _LIST_FIELDS,
        _LIST_OWNERS,
        _LIST_PATHS,
        _GET_PATH,
        _CREATE_PATH,
        _UPDATE_PATH,
        _SET_PATH_LINKS,
        *_CONTENT_TOOLS,
        _SET_PATH_STATUS,
    )
}


def tool_descriptors(allowed: Callable[[audit.Tool], bool]) -> list[JsonObject]:
    """The `tools/list` entries of the tools `allowed` accepts, reads first."""
    return [tool.descriptor() for tool in TOOLS.values() if allowed(tool.name)]
