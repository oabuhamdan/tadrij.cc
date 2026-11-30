"""The all-contributions table of A05: every path, newest first, filtered by status."""

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.admin_contributions.schemas import (
    AdminContribAuthor,
    AdminContribRef,
    AdminContribRow,
    ContribStatusFilter,
)
from app.auth.models import Account
from app.contributions.models import Contribution
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.roadmaps.models import Path, Topic

_date = func.coalesce(Contribution.decided_at, Contribution.submitted_at)
_visible = Contribution.hidden_at.is_(None)
_FILTERS: dict[ContribStatusFilter, list[ColumnElement[bool]]] = {
    ContribStatusFilter.all: [],
    ContribStatusFilter.in_review: [_visible, Contribution.status.in_(("in_review", "snoozed"))],
    ContribStatusFilter.accepted: [_visible, Contribution.status == "accepted"],
    ContribStatusFilter.not_accepted: [
        _visible,
        Contribution.status.in_(("declined", "duplicate")),
    ],
    ContribStatusFilter.hidden: [Contribution.hidden_at.is_not(None)],
}
_STATE_OF_STATUS = {
    "in_review": "in_review",
    "snoozed": "in_review",
    "accepted": "accepted",
    "changes_requested": "changes_requested",
    "declined": "not_accepted",
    "duplicate": "not_accepted",
}


def _state(hidden: bool, status: str) -> str:
    """A hidden contribution shows as hidden whatever its review status."""
    return "hidden" if hidden else _STATE_OF_STATUS[status]


def list_contributions(
    session: Session, status: ContribStatusFilter, path_slug: str | None, page: PageParams
) -> Page[AdminContribRow]:
    """Contributions of every path (or one), newest decision or submission first; two statements."""
    wanted = list(_FILTERS[status])
    if path_slug is not None:
        wanted.append(Path.slug == path_slug)
    base = (
        select(Contribution, Account, Topic, Path, _date)
        .join(Account, Account.id == Contribution.account_id)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(*wanted)
    )
    rows = session.execute(
        base.order_by(_date.desc(), Contribution.id.desc()).limit(page.limit).offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(base.order_by(None).subquery()))
    items = [
        AdminContribRow(
            id=contribution.id,
            title=contribution.title,
            author=AdminContribAuthor(name=author.display_name),
            path=AdminContribRef(
                slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)
            ),
            topic=AdminContribRef(
                slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
            ),
            state=_state(contribution.hidden_at is not None, contribution.status),
            date=date,
        )
        for contribution, author, topic, path, date in rows
    ]
    return Page(items=items, total=total or 0, limit=page.limit, offset=page.offset)
