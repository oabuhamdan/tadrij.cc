"""Bearer-token authentication of model calls (ADR 0017).

`require_ai_token` is the access policy of every `/api/ai/*` and `/api/mcp` route. It never
looks at the session cookie. In order: a valid token (401 `invalid_token`, one generic answer
for every failure), the per-token rate limit (429), then the route's own checks: the switch
(403 `ai_paths_disabled`), the scope (403 `insufficient_scope`) and the write limit (429), see
`scopes.require_scope`.
"""

import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.ai_paths import audit, settings_service
from app.ai_paths.models import AiToken, Scope
from app.ai_paths.scope_rules import scopes_of
from app.ai_paths.tokens_service import hash_secret
from app.auth.models import AccountRole
from app.auth.schemas import Role
from app.core import clock
from app.core.access import access_policy
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.rate_limit import enforce_limit
from app.core.settings import Settings

MAX_HEADER_LENGTH = 128
TOUCH_EVERY = timedelta(minutes=1)
RATE_BUCKET = "ai-token"
_BEARER = re.compile(r"^Bearer ([A-Za-z0-9_-]+)$", re.IGNORECASE)


@dataclass(frozen=True)
class AiCaller:
    """The token a model call came with and the admin who issued it."""

    token_id: int
    admin_account_id: int
    scopes: frozenset[Scope]


def _invalid() -> ApiError:
    return ApiError(
        401,
        "invalid_token",
        "The token is missing, invalid, expired or revoked.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _secret_from(request: Request) -> str:
    """The token in `Authorization: Bearer <token>`; 401 when absent or malformed."""
    header = request.headers.get("authorization", "")
    match = _BEARER.fullmatch(header) if len(header) <= MAX_HEADER_LENGTH else None
    if match is None:
        raise _invalid()
    return match.group(1)


@access_policy
def require_ai_token(request: Request, session: SessionDep) -> AiCaller:
    """The caller behind a valid bearer token: not revoked, not expired and an issuer who
    still has the admin role (checked on every call). 401 `invalid_token` otherwise; 429 above the
    per-token limit. Stamps `last_used_at` at most once a minute."""
    now = clock.now()
    still_admin = exists().where(
        AccountRole.account_id == AiToken.admin_account_id, AccountRole.role == Role.admin.value
    )
    token = session.scalar(
        select(AiToken).where(
            AiToken.token_hash == hash_secret(_secret_from(request)),
            AiToken.revoked_at.is_(None),
            AiToken.expires_at > now,
            still_admin,
        )
    )
    if token is None:
        raise _invalid()
    settings: Settings = request.app.state.settings
    enforce_limit(request, RATE_BUCKET, f"token:{token.id}", settings.ai_paths_per_minute)
    if token.last_used_at is None or now - token.last_used_at >= TOUCH_EVERY:
        token.last_used_at = now
        session.flush()
    return AiCaller(
        token_id=token.id,
        admin_account_id=token.admin_account_id,
        scopes=scopes_of(token.scopes),
    )


AiCallerDep = Annotated[AiCaller, Depends(require_ai_token)]


def check_enabled(session: Session, caller: AiCaller, tool: audit.Tool) -> None:
    """403 `ai_paths_disabled` while the switch is off, after writing the `disabled` audit row
    for `tool` (the switch is read on every call, ADR 0017)."""
    if settings_service.is_enabled(session):
        return
    audit.record_call(session, caller.token_id, tool, "disabled")
    raise ApiError(403, "ai_paths_disabled", "AI path creation is turned off.")
