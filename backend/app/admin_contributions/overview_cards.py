"""Review speed per live path for the A05 cards (spec feature 3 `contribution-overview`).

Hidden contributions count in nothing. One grouped statement builds the page, one counts paths.
"""

from datetime import timedelta

from sqlalchemy import Float, extract, func, select
from sqlalchemy.orm import Session

from app.admin_contributions.schemas import AdminContribOwner, AdminContribPathCard
from app.contributions.models import Contribution
from app.core import clock
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

WAITING_DAYS = 5  # design note: A05 "contributions wait more than 5 days"
DECIDED_FOR_RATE = ("accepted", "declined", "duplicate")  # changes requested is not a verdict
PENDING = ("in_review", "snoozed")


def _percent(accepted: int, decided: int) -> int | None:
    """Accepted over decided as a whole percent, half rounded up; None with nothing decided."""
    return None if decided == 0 else (200 * accepted + decided) // (2 * decided)


def list_cards(session: Session, page: PageParams) -> Page[AdminContribPathCard]:
    """Live paths in catalogue order with their counts, average review time and rate."""
    waiting_before = clock.now() - timedelta(days=WAITING_DAYS)
    accepted = func.count(Contribution.id).filter(Contribution.status == "accepted")
    pending = func.count(Contribution.id).filter(Contribution.status.in_(PENDING))
    decided = func.count(Contribution.id).filter(Contribution.status.in_(DECIDED_FOR_RATE))
    waiting = func.count(Contribution.id).filter(
        Contribution.status == "in_review",
        func.coalesce(Contribution.resubmitted_at, Contribution.submitted_at) < waiting_before,
    )
    seconds = func.avg(
        extract("epoch", Contribution.decided_at - Contribution.submitted_at)
    ).filter(Contribution.status.in_(DECIDED_FOR_RATE))
    rows = session.execute(
        select(Path, Trainer, accepted, pending, decided, waiting, seconds.cast(Float))
        .outerjoin(Trainer, Trainer.id == Path.owner_id)
        .outerjoin(Topic, Topic.path_id == Path.id)
        .outerjoin(
            Contribution,
            (Contribution.topic_id == Topic.id) & Contribution.hidden_at.is_(None),
        )
        .where(Path.status == "live")
        .group_by(Path.id, Trainer.id)
        .order_by(Path.display_order, Path.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(Path).where(Path.status == "live"))
    items = [
        AdminContribPathCard(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            owner=_owner(owner),
            accepted=accepted_count,
            pending=pending_count,
            avg_review_days=None if avg is None else round(avg / 86400, 1),
            acceptance_percent=_percent(accepted_count, decided_count),
            waiting_over_5_days=waiting_count,
        )
        for path, owner, accepted_count, pending_count, decided_count, waiting_count, avg in rows
    ]
    return Page(items=items, total=total or 0, limit=page.limit, offset=page.offset)


def _owner(owner: Trainer | None) -> AdminContribOwner | None:
    if owner is None:
        return None
    return AdminContribOwner(name=Localized(ar=owner.name_ar, en=owner.name_en))
