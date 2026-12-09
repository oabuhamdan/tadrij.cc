"""AI path creation routes: admin switch and tokens, and the routes a model calls with a token."""

from functools import partial
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status
from fastapi.responses import JSONResponse

from app.ai_paths import (
    audit,
    calls_service,
    create_service,
    edit_path_service,
    fields_service,
    mcp,
    read_service,
    scopes,
    settings_service,
    status_service,
    tokens_service,
)
from app.ai_paths.audit import Outcome, Tool
from app.ai_paths.auth import AiCallerDep
from app.ai_paths.create_schemas import AiPathCreateBody, AiPathCreated
from app.ai_paths.edit_content_router import add_content_routes
from app.ai_paths.edit_schemas import AiPathStatusBody, AiPathStatusOut, AiPathUpdateBody
from app.ai_paths.mcp_tools import ToolContext
from app.ai_paths.read_schemas import (
    DEFAULT_PATHS_LIMIT,
    MAX_OWNERS_LIMIT,
    MAX_PATHS_LIMIT,
    AiOwnerRow,
    AiPathDetail,
    AiPathHeader,
    AiPathRow,
    ReadStatus,
)
from app.ai_paths.schemas import (
    AiFieldRow,
    CallRow,
    IssuedToken,
    SettingForm,
    SettingOut,
    TokenIssueForm,
    TokenRow,
)
from app.auth.policies import CurrentAccount, require_admin
from app.core.db import SessionDep
from app.core.errors import ApiError, ApiErrorBody
from app.core.pagination import MAX_OFFSET, Page, PageParams
from app.core.rate_limit import rate_limit
from app.core.settings import Settings
from app.path_editor.links_schemas import PathLinksBody, PathLinksOut

router = APIRouter(tags=["ai-paths"])


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(_settings)]


@router.get("/admin/ai-paths/setting", dependencies=[Depends(require_admin)])
def get_setting(session: SessionDep, settings: SettingsDep) -> SettingOut:
    """The switch, its last change and the MCP and REST addresses."""
    return settings_service.get_setting(session, settings.public_base_url)


@router.put(
    "/admin/ai-paths/setting",
    dependencies=[Depends(require_admin), Depends(rate_limit("admin-write"))],
)
def put_setting(
    form: SettingForm,
    session: SessionDep,
    settings: SettingsDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> SettingOut:
    """Turn AI path creation on or off; logged by admin id when it changes."""
    return settings_service.set_enabled(session, form.enabled, actor.id, settings.public_base_url)


MAX_TOKEN_ID = 2**31 - 1
TokenIdParam = Annotated[int, Path(ge=1, le=MAX_TOKEN_ID)]
ISSUE_ERRORS: dict[int | str, dict[str, Any]] = {
    409: {"model": ApiErrorBody, "description": "ai_paths_disabled, too_many_tokens, no_field"},
    422: {"model": ApiErrorBody, "description": "validation_error (fields.scopes)"},
}
CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    409: {"model": ApiErrorBody, "description": "needs_trainer_profile"},
    422: {
        "model": ApiErrorBody,
        "description": "validation_error, unknown_ref, no_levels, too_many_resources, "
        "needs_parent, parent_must_be_topic, step_full, would_cycle, invalid_url, both_languages",
    },
}
AI_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"model": ApiErrorBody, "description": "invalid_token"},
    403: {"model": ApiErrorBody, "description": "ai_paths_disabled, insufficient_scope"},
    429: {"model": ApiErrorBody, "description": "rate_limited"},
}


class TokenListParams(PageParams):
    """`?limit=1..50` (default 20) and `?offset=0..10000` for the token and call lists."""

    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
        offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
    ) -> None:
        super().__init__(limit=limit, offset=offset)


class CallListParams(TokenListParams):
    """The call list's page window plus optional `outcome`, `tool` and `token` (id) filters."""

    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
        offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
        outcome: Outcome | None = None,
        tool: Tool | None = None,
        token: Annotated[int | None, Query(ge=1, le=2**62)] = None,
    ) -> None:
        super().__init__(limit=limit, offset=offset)
        self.filters = calls_service.CallFilters(outcome=outcome, tool=tool, token_id=token)


@router.get("/admin/ai-paths/tokens", dependencies=[Depends(require_admin)])
def list_tokens(
    params: Annotated[TokenListParams, Depends()], session: SessionDep
) -> Page[TokenRow]:
    """Every admin's tokens, newest first: prefix and status, never the secret."""
    return tokens_service.list_tokens(session, params)


@router.get("/admin/ai-paths/calls", dependencies=[Depends(require_admin)])
def list_calls(params: Annotated[CallListParams, Depends()], session: SessionDep) -> Page[CallRow]:
    """Recent model calls, newest first, filterable by outcome, tool and token: action, target,
    status change, token label and scopes and path; no secrets."""
    return calls_service.list_calls(session, params, params.filters)


@router.post(
    "/admin/ai-paths/tokens",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("admin-write"))],
    responses=ISSUE_ERRORS,
)
def issue_token(
    form: TokenIssueForm,
    session: SessionDep,
    response: Response,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> IssuedToken:
    """Issue a token with the chosen scopes for the signed-in admin; the secret is in this
    response only."""
    response.headers["Cache-Control"] = "no-store"
    return tokens_service.issue(session, actor.id, form.label, form.expires_in_days, form.scopes)


@router.delete(
    "/admin/ai-paths/tokens/{token_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limit("admin-write"))],
    responses={404: {"model": ApiErrorBody, "description": "token_not_found"}},
)
def revoke_token(
    token_id: TokenIdParam,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> None:
    """Revoke a token at once; revoking twice is fine. Works while the switch is off."""
    tokens_service.revoke(session, token_id, actor.id)


@router.get(
    "/ai/fields",
    dependencies=[Depends(scopes.require_scope("list_fields"))],
    responses=AI_ERRORS,
)
def list_fields(
    caller: AiCallerDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> Page[AiFieldRow]:
    """The fields a model may name, in catalogue order (token route, switch on)."""
    page = fields_service.list_fields(session, PageParams(limit, offset))
    audit.record_call(session, caller.token_id, "list_fields", "listed")
    return page


READ_ERRORS: dict[int | str, dict[str, Any]] = {
    **AI_ERRORS,
    404: {"model": ApiErrorBody, "description": "path_not_found (unknown or out of reach)"},
}


@router.get(
    "/ai/owners",
    dependencies=[Depends(scopes.require_scope("list_owners"))],
    responses=AI_ERRORS,
)
def list_owners(
    caller: AiCallerDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=MAX_OWNERS_LIMIT)] = MAX_OWNERS_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> Page[AiOwnerRow]:
    """The trainer profiles a path can name as owner: `{slug, name}` in the admin's order."""
    return read_service.list_owners(session, caller, PageParams(limit, offset))


@router.get(
    "/ai/paths",
    dependencies=[Depends(scopes.require_scope("list_paths"))],
    responses=AI_ERRORS,
)
def list_paths(
    caller: AiCallerDep,
    session: SessionDep,
    status: ReadStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_PATHS_LIMIT)] = DEFAULT_PATHS_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> Page[AiPathRow]:
    """The paths the token reaches (AI-created, or all with `paths:all`), with go-live state."""
    return read_service.list_paths(session, caller, PageParams(limit, offset), status)


@router.get(
    "/ai/paths/{slug}",
    dependencies=[Depends(scopes.require_scope("get_path"))],
    responses=READ_ERRORS,
)
def get_path(
    slug: str, caller: AiCallerDep, session: SessionDep, settings: SettingsDep
) -> AiPathDetail:
    """One whole path with topics, levels, resources, links and go-live data; 404 outside reach."""
    return read_service.get_path(session, caller, slug, settings.public_base_url)


@router.post(
    "/ai/paths",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(scopes.require_scope("create_path"))],
    responses={**AI_ERRORS, **CREATE_ERRORS},
)
def create_path(
    body: AiPathCreateBody, caller: AiCallerDep, session: SessionDep, settings: SettingsDep
) -> AiPathCreated:
    """Create a whole draft path in one transaction (token route, switch on); never live."""
    return create_service.create_path(session, caller, body, settings.public_base_url)


EDIT_ERRORS: dict[int | str, dict[str, Any]] = {
    **READ_ERRORS,
    409: {"model": ApiErrorBody, "description": "path_incomplete"},
    422: {
        "model": ApiErrorBody,
        "description": "validation_error, backup_same_as_owner, backup_without_owner, "
        "invalid_hours, invalid_review_date, invalid_url, link_host_mismatch",
    },
}
PathSlug = Annotated[str, Path(max_length=256)]  # a malformed slug is 404, checked in `reach`


@router.patch(
    "/ai/paths/{slug}",
    dependencies=[Depends(scopes.require_scope("update_path"))],
    responses=EDIT_ERRORS,
)
def update_path(
    slug: PathSlug, body: AiPathUpdateBody, caller: AiCallerDep, session: SessionDep
) -> AiPathHeader:
    """Change path-level fields (never status) within the token's reach; admin rules apply."""
    return edit_path_service.update_path(session, caller, slug, body)


@router.put(
    "/ai/paths/{slug}/links",
    dependencies=[Depends(scopes.require_scope("set_path_links"))],
    responses=EDIT_ERRORS,
)
def set_path_links(
    slug: PathSlug, body: PathLinksBody, caller: AiCallerDep, session: SessionDep
) -> PathLinksOut:
    """Replace all of a path's community links (0..10) within the token's reach."""
    return edit_path_service.set_path_links(session, caller, slug, body)


@router.put(
    "/ai/paths/{slug}/status",
    dependencies=[Depends(scopes.require_scope("set_path_status"))],
    responses=EDIT_ERRORS,
)
def set_path_status(
    slug: PathSlug, body: AiPathStatusBody, caller: AiCallerDep, session: SessionDep
) -> AiPathStatusOut:
    """Make a path draft, coming soon or live (live makes it public; draft takes it off the
    site), within the token's reach and by the admin go-live rules."""
    return status_service.set_path_status(session, caller, slug, body)


add_content_routes(router)


def _own_or_configured_origin(request: Request, settings: SettingsDep) -> None:
    """403 `forbidden_origin` when an `Origin` header names a site that is neither a configured
    CORS origin nor the public base URL (DNS-rebinding guard of the MCP transport spec); no
    `Origin` (a non-browser client) passes. The request's own Host is not trusted: a rebinding
    attacker controls it."""
    origin = request.headers.get("origin")
    allowed = {*settings.cors_origins, settings.public_base_url.rstrip("/")}
    if origin is not None and origin not in allowed:
        raise ApiError(403, "forbidden_origin", "This origin may not call the MCP server.")


async def _raw_body(request: Request) -> bytes:
    """The request body as received; the MCP layer parses it so bad JSON is a JSON-RPC error."""
    return await request.body()


MCP_ERRORS: dict[int | str, dict[str, Any]] = {
    **AI_ERRORS,
    400: {"description": "A JSON-RPC error object: -32700 parse error, -32600 invalid request"},
    405: {"model": ApiErrorBody, "description": "method_not_allowed (GET: no event stream)"},
}


@router.post(
    "/mcp",
    dependencies=[Depends(_own_or_configured_origin)],
    responses=MCP_ERRORS,
    response_class=JSONResponse,
)
def mcp_endpoint(
    raw_body: Annotated[bytes, Depends(_raw_body)],
    request: Request,
    caller: AiCallerDep,
    session: SessionDep,
    settings: SettingsDep,
) -> Response:
    """The MCP server: one JSON-RPC message per POST, bearer token, stateless (ADR 0017).
    `GET` is answered 405 by routing, since the server offers no event stream."""
    context = ToolContext(
        session, caller, settings.public_base_url, partial(scopes.limit_write, request, caller)
    )
    reply = mcp.handle(raw_body, context, request.headers.get("mcp-protocol-version"))
    if reply.body is None:
        return Response(status_code=status.HTTP_202_ACCEPTED)
    return JSONResponse(reply.body, status_code=reply.status)
