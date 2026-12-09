"""The admin list of recent model calls (ADR 0017): read-only over the `ai_path_call` audit."""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.ai_paths.audit import Outcome, Tool
from app.ai_paths.models import AiPathCall, AiToken
from app.ai_paths.schemas import CallPath, CallRow, CallToken
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.roadmaps.models import Path


@dataclass(frozen=True)
class CallFilters:
    """Optional exact-match filters; each is validated against its enum or range at the router."""

    outcome: Outcome | None = None
    tool: Tool | None = None
    token_id: int | None = None


def list_calls(
    session: Session, page: PageParams, filters: CallFilters | None = None
) -> Page[CallRow]:
    """One page of calls, newest first: two statements whatever the size. A call whose token
    or path was deleted shows `null` there; a revoked token keeps its label and scopes."""
    conditions = _conditions(filters or CallFilters())
    rows = session.execute(
        select(AiPathCall, AiToken.label, AiToken.scopes, Path.slug, Path.title_ar, Path.title_en)
        .outerjoin(AiToken, AiToken.id == AiPathCall.token_id)
        .outerjoin(Path, Path.id == AiPathCall.path_id)
        .where(*conditions)
        .order_by(AiPathCall.created_at.desc(), AiPathCall.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(AiPathCall).where(*conditions)) or 0
    items = [
        CallRow(
            id=call.id,
            created_at=call.created_at,
            tool=call.tool,
            outcome=call.outcome,
            token=None
            if label is None or scopes is None
            else CallToken(id=call.token_id, label=label, scopes=scopes),
            path=None
            if slug is None
            else CallPath(slug=slug, title=Localized(ar=title_ar, en=title_en)),
            status_before=call.status_before,
            status_after=call.status_after,
            target=call.target,
        )
        for call, label, scopes, slug, title_ar, title_en in rows
    ]
    return Page[CallRow](items=items, total=total, limit=page.limit, offset=page.offset)


def _conditions(filters: CallFilters) -> list[ColumnElement[bool]]:
    """The WHERE terms for the filters that were given."""
    conditions: list[ColumnElement[bool]] = []
    if filters.outcome is not None:
        conditions.append(AiPathCall.outcome == filters.outcome)
    if filters.tool is not None:
        conditions.append(AiPathCall.tool == filters.tool)
    if filters.token_id is not None:
        conditions.append(AiPathCall.token_id == filters.token_id)
    return conditions
