"""The MCP protocol layer: parse one JSON-RPC message, dispatch it, shape the reply (ADR 0017).

Stateless MCP over Streamable HTTP, JSON only: no sessions, no SSE, no batches (as in the
2025-06-18 revision). This module knows nothing of HTTP beyond status numbers; `router.py`
reads the request and writes the response. Methods: `initialize`, `ping`, `tools/list`,
`tools/call`; notifications and client responses are accepted without a reply.

Protocol errors (bad JSON, bad request, unknown method, unknown tool, bad params) are JSON-RPC
`error` objects. A tool that runs and refuses (invalid arguments, business rules) is a normal
result with `isError: true`, so the model reads the reason and corrects itself.
"""

import json
from dataclasses import dataclass
from typing import Any

from app.ai_paths import audit, scopes, settings_service
from app.ai_paths.mcp_tools import TOOLS, ToolContext, ToolOutput, tool_descriptors
from app.core.errors import ApiError

JsonObject = dict[str, Any]

LATEST_VERSION = "2025-06-18"
SUPPORTED_VERSIONS = ("2025-06-18", "2025-03-26")
SERVER_NAME = "tadrij"
SERVER_VERSION = "1.0.0"
INSTRUCTIONS = (
    "Tadrij is a learning-roadmaps site. Use create_path to draft a whole learning path "
    "(topics, levels, summaries, hours, checklists and resource links) in one call. "
    "Tools by scope: list_fields, list_owners, list_paths and get_path need only a valid "
    "token; create_path needs paths:create; update_path and set_path_links (change a path's "
    "title, summary, field, audience, hours, cover, owners, review date and links) and the "
    "content tools create_topic, update_topic, delete_topic, put_level, delete_level, "
    "put_position (move a topic on the map at one depth), create_resource, replace_resource "
    "and delete_resource need paths:edit; the delete tools are permanent. "
    "Name a topic by the `slug` get_path returns and a resource by its `id`. "
    "Call list_fields first: `field` must be the slug of one of them; if none fits exactly, "
    "choose the closest, never invent one. `meta` of a resource is its duration or format "
    "(`2 h`, `Self-paced`), not a description. The same resource url may repeat. Add an "
    "audience and hours so an admin can make the path live. Every text is needed in "
    "Arabic (`ar`) and English (`en`). The path is saved as a DRAFT owned by the admin who "
    "issued your token; it is never public until it is published. Your token's scopes decide "
    "which tools you see: a create-only token cannot publish, edit or delete. A refused call "
    "creates nothing: read the error `fields` (keys such as "
    "topics.2.levels.0.resources.1.url), fix those values and call again."
)

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602


@dataclass(frozen=True)
class McpReply:
    """What to send back: an HTTP status and a JSON body (None means 202 with no body)."""

    status: int
    body: JsonObject | None


ACCEPTED = McpReply(202, None)


def _error(code: int, message: str, request_id: object = None, status: int = 200) -> McpReply:
    body = {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}
    return McpReply(status, body)


def _result(request_id: object, result: JsonObject) -> McpReply:
    return McpReply(200, {"jsonrpc": "2.0", "id": request_id, "result": result})


def handle(raw_body: bytes, context: ToolContext, protocol_header: str | None = None) -> McpReply:
    """Answer one POST body: a request gets a reply; a notification or a client response is
    accepted (202); anything unreadable gets a JSON-RPC error. Pass the `MCP-Protocol-Version`
    header value so an unsupported one is refused (400) as the spec asks."""
    try:
        message = json.loads(raw_body)
    except (ValueError, RecursionError):
        return _error(PARSE_ERROR, "The body is not valid JSON.", status=400)
    refusal = _structure_error(message)
    if refusal is not None:
        return refusal
    if "method" not in message:
        return ACCEPTED  # a response to a request we never send: nothing to do
    if "id" not in message:
        return ACCEPTED  # a notification: no reply, even for `notifications/initialized`
    request_id = message["id"]
    method = message["method"]
    if method != "initialize" and protocol_header and protocol_header not in SUPPORTED_VERSIONS:
        return _error(INVALID_REQUEST, "Unsupported MCP-Protocol-Version.", request_id, 400)
    params = message.get("params", {})
    if not isinstance(params, dict):
        return _error(INVALID_PARAMS, "params must be an object.", request_id)
    return _dispatch(method, params, request_id, context)


def _structure_error(message: object) -> McpReply | None:
    """A -32600 reply when `message` is not one well-formed JSON-RPC 2.0 message, else None."""
    if isinstance(message, list):
        return _error(INVALID_REQUEST, "Batches are not supported; send one message.", status=400)
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error(INVALID_REQUEST, "The body must be a JSON-RPC 2.0 object.", status=400)
    request_id = message.get("id")
    if "id" in message and (isinstance(request_id, bool) or not isinstance(request_id, str | int)):
        return _error(INVALID_REQUEST, "id must be a string or a number.", status=400)
    if "method" in message and not isinstance(message["method"], str):
        return _error(INVALID_REQUEST, "method must be a string.", request_id, 400)
    if "method" not in message and not ({"result", "error"} & message.keys()):
        return _error(INVALID_REQUEST, "The message has no method.", request_id, 400)
    return None


def _dispatch(method: str, params: JsonObject, request_id: object, ctx: ToolContext) -> McpReply:
    """Route a request to its method; an unknown method is -32601."""
    if method == "initialize":
        return _result(request_id, _initialize(params))
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, _tools_list(ctx))
    if method == "tools/call":
        return _tools_call(params, request_id, ctx)
    return _error(METHOD_NOT_FOUND, f"Method not found: {method[:64]}", request_id)


def _initialize(params: JsonObject) -> JsonObject:
    """Answer the client's version when we speak it, else our latest; no sessions are made."""
    asked = params.get("protocolVersion")
    version = asked if asked in SUPPORTED_VERSIONS else LATEST_VERSION
    return {
        "protocolVersion": version,
        "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        "instructions": INSTRUCTIONS,
    }


def _tools_list(ctx: ToolContext) -> JsonObject:
    """The tools the token's scopes allow (reads always) while the switch is on; none while
    it is off ("off means off")."""
    if not settings_service.is_enabled(ctx.session):
        return {"tools": []}
    return {"tools": tool_descriptors(lambda tool: scopes.allows(ctx.caller, tool))}


def _tools_call(params: JsonObject, request_id: object, ctx: ToolContext) -> McpReply:
    """Run one tool. Order: switch off 403 (audited `disabled`), unknown tool or non-object
    arguments -32602, scope not held 403 `insufficient_scope` (audited `denied`), write limit
    429, then the tool; a refusal by the tool is a result with `isError: true`."""
    name = params.get("name")
    arguments = params.get("arguments", {})
    if not isinstance(name, str) or not isinstance(arguments, dict):
        return _error(INVALID_PARAMS, "name must be a string and arguments an object.", request_id)
    tool = TOOLS.get(name)
    if not settings_service.is_enabled(ctx.session):
        if tool is not None:
            audit.record_call(ctx.session, ctx.caller.token_id, tool.name, "disabled")
        raise ApiError(403, "ai_paths_disabled", "AI path creation is turned off.")
    if tool is None:
        return _error(INVALID_PARAMS, f"Unknown tool: {name[:64]}", request_id)
    scopes.check_scope(ctx.session, ctx.caller, tool.name)
    if scopes.is_write(tool.name):
        ctx.limit_write()
    return _result(request_id, _tool_result(tool.run(ctx, arguments)))


def _tool_result(output: ToolOutput) -> JsonObject:
    """The `tools/call` result: the JSON as text for every client, and as structured content
    when the tool succeeded."""
    result: JsonObject = {
        "content": [{"type": "text", "text": json.dumps(output.data, ensure_ascii=False)}],
        "isError": output.is_error,
    }
    if not output.is_error:
        result["structuredContent"] = output.data
    return result
