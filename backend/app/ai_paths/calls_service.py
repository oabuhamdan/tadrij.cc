"""The admin list of recent model calls (ADR 0017): read-only over the `ai_path_call` audit."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall, AiToken
from app.ai_paths.schemas import CallPath, CallRow, CallToken
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.roadmaps.models import Path


def list_calls(session: Session, page: PageParams) -> Page[CallRow]:
    """One page of calls, newest first: two statements whatever the size. A call whose token
    or path was deleted shows `null` there; a revoked token keeps its label."""
    rows = session.execute(
        select(AiPathCall, AiToken.label, Path.slug, Path.title_ar, Path.title_en)
        .outerjoin(AiToken, AiToken.id == AiPathCall.token_id)
        .outerjoin(Path, Path.id == AiPathCall.path_id)
        .order_by(AiPathCall.created_at.desc(), AiPathCall.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(AiPathCall)) or 0
    items = [
        CallRow(
            id=call.id,
            created_at=call.created_at,
            tool=call.tool,
            outcome=call.outcome,
            token=None if label is None else CallToken(id=call.token_id, label=label),
            path=None
            if slug is None
            else CallPath(slug=slug, title=Localized(ar=title_ar, en=title_en)),
        )
        for call, label, slug, title_ar, title_en in rows
    ]
    return Page[CallRow](items=items, total=total, limit=page.limit, offset=page.offset)
