"""AI path creation routes: admin switch and tokens, and the routes a model calls with a token."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status

from app.ai_paths import audit, create_service, fields_service, settings_service, tokens_service
from app.ai_paths.auth import AiCallerDep, ensure_enabled
from app.ai_paths.create_schemas import AiPathCreateBody, AiPathCreated
from app.ai_paths.schemas import (
    AiFieldRow,
    IssuedToken,
    SettingForm,
    SettingOut,
    TokenIssueForm,
    TokenRow,
)
from app.auth.policies import CurrentAccount, require_admin
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import MAX_OFFSET, Page, PageParams
from app.core.rate_limit import rate_limit
from app.core.settings import Settings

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
    403: {"model": ApiErrorBody, "description": "ai_paths_disabled"},
    429: {"model": ApiErrorBody, "description": "rate_limited"},
}


class TokenListParams(PageParams):
    """`?limit=1..50` (default 20) and `?offset=0..10000` for the token list."""

    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
        offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
    ) -> None:
        super().__init__(limit=limit, offset=offset)


@router.get("/admin/ai-paths/tokens", dependencies=[Depends(require_admin)])
def list_tokens(
    params: Annotated[TokenListParams, Depends()], session: SessionDep
) -> Page[TokenRow]:
    """Every admin's tokens, newest first: prefix and status, never the secret."""
    return tokens_service.list_tokens(session, params)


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
    """Issue a token for the signed-in admin; the secret is in this response only."""
    response.headers["Cache-Control"] = "no-store"
    return tokens_service.issue(session, actor.id, form.label, form.expires_in_days)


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
    dependencies=[Depends(ensure_enabled("list_fields"))],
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


@router.post(
    "/ai/paths",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(ensure_enabled("create_path"))],
    responses={**AI_ERRORS, **CREATE_ERRORS},
)
def create_path(
    body: AiPathCreateBody, caller: AiCallerDep, session: SessionDep, settings: SettingsDep
) -> AiPathCreated:
    """Create a whole draft path in one transaction (token route, switch on); never live."""
    return create_service.create_path(session, caller, body, settings.public_base_url)
