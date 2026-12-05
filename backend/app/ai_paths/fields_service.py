"""The field list a model reads before it creates a path (`GET /api/ai/fields`)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai_paths.schemas import AiFieldRow
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.fields.models import Field


def list_fields(session: Session, page: PageParams) -> Page[AiFieldRow]:
    """One page of fields in catalogue order (display order, then slug)."""
    rows = session.scalars(
        select(Field)
        .order_by(Field.display_order, Field.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(Field)) or 0
    return Page[AiFieldRow](
        items=[AiFieldRow(slug=f.slug, name=Localized(ar=f.name_ar, en=f.name_en)) for f in rows],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )
