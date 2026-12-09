"""Token scopes, path reach, audited writes and the write limit (ADR 0018).

`TOOL_SCOPE` is the one table saying which scope each tool needs; the REST routes (through
`require_scope`) and the MCP `tools/list` and `tools/call` both read it, so the two transports
cannot disagree. A tool missing from the table is refused (deny by default).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Request
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.ai_paths import audit
from app.ai_paths.auth import AiCaller, AiCallerDep, check_enabled
from app.ai_paths.models import AiCreatedPathRecord, Scope
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.rate_limit import enforce_limit
from app.core.settings import Settings
from app.roadmaps.models import Path
from app.trainers.models import SLUG_PATTERN

__all__ = [
    "TOOL_SCOPE",
    "Scope",
    "audited_write",
    "reach",
    "reach_for_write",
    "require_scope",
    "restrict_to_reach",
]

WRITE_BUCKET = "ai-token-write"
MAX_SLUG_LENGTH = 64
_SLUG = re.compile(SLUG_PATTERN)

# design note: ADR 0018 scope table. None = any valid token (a read); every other tool names the
# scope it needs. `paths:all` is not a tool scope: it only widens reach.
TOOL_SCOPE: dict[audit.Tool, Scope | None] = {
    "list_fields": None,
    "list_owners": None,
    "list_paths": None,
    "get_path": None,
    "create_path": "paths:create",
    "update_path": "paths:edit",
    "set_path_links": "paths:edit",
    "create_topic": "paths:edit",
    "update_topic": "paths:edit",
    "delete_topic": "paths:edit",
    "put_level": "paths:edit",
    "delete_level": "paths:edit",
    "put_position": "paths:edit",
    "create_resource": "paths:edit",
    "replace_resource": "paths:edit",
    "delete_resource": "paths:edit",
    "set_path_status": "paths:publish",
}
# Tools that can change `paths.status`: their audit row carries the status before and after.
STATUS_TOOLS: frozenset[audit.Tool] = frozenset({"create_path", "set_path_status"})


def is_write(tool: audit.Tool) -> bool:
    """A tool that changes data (it needs a scope); reads need none."""
    return TOOL_SCOPE[tool] is not None


def allows(caller: AiCaller, tool: audit.Tool) -> bool:
    """Whether the token's scopes cover `tool`; a tool without a row is never allowed."""
    if tool not in TOOL_SCOPE:
        return False
    needed = TOOL_SCOPE[tool]
    return needed is None or needed in caller.scopes


def _denied(tool: audit.Tool) -> ApiError:
    needed = TOOL_SCOPE.get(tool)
    return ApiError(
        403, "insufficient_scope", f"This token needs the {needed} scope to call {tool}."
    )


def check_scope(session: Session, caller: AiCaller, tool: audit.Tool) -> None:
    """403 `insufficient_scope` (audited `denied`) when the token's scopes do not cover `tool`."""
    if allows(caller, tool):
        return
    audit.record_call(session, caller.token_id, tool, "denied")
    raise _denied(tool)


def limit_write(request: Request, caller: AiCaller) -> None:
    """429 `rate_limited` above the token's write limit per minute (reads are not counted)."""
    settings: Settings = request.app.state.settings
    enforce_limit(
        request, WRITE_BUCKET, f"token:{caller.token_id}", settings.ai_paths_writes_per_minute
    )


@dataclass(frozen=True)
class ScopeGuard:
    """A route dependency for one tool: switch on (403), scope held (403), write limit (429).

    The class keeps its `tool` so a test can list the routes and match each with the table.
    """

    tool: audit.Tool

    def __call__(self, request: Request, caller: AiCallerDep, session: SessionDep) -> None:
        check_enabled(session, caller, self.tool)
        check_scope(session, caller, self.tool)
        if is_write(self.tool):
            limit_write(request, caller)


def require_scope(tool: audit.Tool) -> ScopeGuard:
    """The dependency every `/api/ai/*` route of `tool` declares."""
    return ScopeGuard(tool)


def reach(session: Session, caller: AiCaller, slug: str) -> int:
    """The id of path `slug` when the token may touch it: any path with `paths:all`, otherwise
    only a path a model created. A malformed, unknown or out-of-reach slug is one 404
    `path_not_found`, so nothing tells a model which paths exist."""
    if len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug):
        statement = select(Path.id).where(Path.slug == slug)
        if "paths:all" not in caller.scopes:
            statement = statement.join(AiCreatedPathRecord, AiCreatedPathRecord.path_id == Path.id)
        path_id = session.scalar(statement)
        if path_id is not None:
            return path_id
    raise ApiError(404, "path_not_found", "No such path.")


def reach_for_write(session: Session, caller: AiCaller, tool: audit.Tool, slug: str) -> int:
    """`reach` for a write tool: an out-of-reach slug is audited `rejected` (without a path id)
    before the 404 is raised."""
    try:
        return reach(session, caller, slug)
    except ApiError:
        audit.record_call(session, caller.token_id, tool, "rejected")
        raise


def restrict_to_reach(statement: Select[tuple[Path]], caller: AiCaller) -> Select[tuple[Path]]:
    """`statement` (a select over `Path`) limited to the paths the token reaches: all of them
    with `paths:all`, otherwise only those a model created. The list reads use it so a list and
    `reach` never disagree."""
    if "paths:all" in caller.scopes:
        return statement
    return statement.where(Path.id.in_(select(AiCreatedPathRecord.path_id)))


def _status_of(session: Session, path_id: int | None) -> audit.PathStatus | None:
    if path_id is None:
        return None
    status: audit.PathStatus | None = session.scalar(select(Path.status).where(Path.id == path_id))
    return status


def audited_write[R](
    session: Session,
    caller: AiCaller,
    tool: audit.Tool,
    path_id: int | None,
    target: str | None,
    work: Callable[[], R],
    *,
    outcome: audit.Outcome = "changed",
    path_id_of: Callable[[R], int | None] | None = None,
    target_of: Callable[[R], str | None] | None = None,
) -> R:
    """Run `work` in a savepoint and audit it, in one place for every write.

    Success audits `outcome` (`changed`, or `created` for a new path) with the path id, the
    target and, for a tool that can change it, the path status before and after. An `ApiError`
    rolls the savepoint back, audits `rejected` (with the status before) and is raised again;
    the audit commits either way. `path_id_of` names the path of a result when the path did not
    exist before; `target_of` names the target of a result when it is only known afterwards (a
    created topic's slug).
    """
    tracks_status = tool in STATUS_TOOLS
    before = _status_of(session, path_id) if tracks_status else None
    try:
        with session.begin_nested():
            result = work()
    except ApiError:
        audit.record_call(
            session, caller.token_id, tool, "rejected", path_id, before, target=target
        )
        raise
    written_id = path_id_of(result) if path_id_of is not None else path_id
    after = _status_of(session, written_id) if tracks_status else None
    target = target_of(result) if target_of is not None else target
    audit.record_call(session, caller.token_id, tool, outcome, written_id, before, after, target)
    return result
