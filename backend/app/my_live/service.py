"""The student's registered sessions, missed recordings and side-menu badge (design S05).

Every query is scoped to one account and fixed in size: one count and one page per list.
"""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.i18n import Localized
from app.core.pagination import PageParams
from app.live.models import LiveRegistration, LiveSession
from app.live.schemas import LivePathRef
from app.live.states import STARTING_SOON_WINDOW, can_join, session_status
from app.my_live.schemas import MyLiveSession, MyLiveSessionsPage, MyLiveTrainer
from app.roadmaps.models import Path
from app.trainers.models import Trainer

BADGE_WINDOW = timedelta(hours=24)  # design note: PanelSide badge counts the next 24 hours


def _ends_at() -> Any:
    return LiveSession.starts_at + func.make_interval(0, 0, 0, 0, 0, LiveSession.duration_minutes)


def _registered() -> Select[tuple[Any, ...]]:
    """Sessions the account registered for, with trainer and path (rows, not entities)."""
    columns: list[Any] = [
        LiveSession.slug,
        LiveSession.title_ar,
        LiveSession.title_en,
        LiveSession.starts_at,
        LiveSession.duration_minutes,
        LiveSession.platform,
        LiveSession.join_url,
        LiveSession.recording_url.is_not(None).label("has_recording"),
        Trainer.slug.label("trainer_slug"),
        Trainer.name_ar.label("trainer_name_ar"),
        Trainer.name_en.label("trainer_name_en"),
        Path.slug.label("path_slug"),
        Path.title_ar.label("path_title_ar"),
        Path.title_en.label("path_title_en"),
    ]
    return (
        select(*columns)
        .select_from(LiveRegistration)
        .join(LiveSession, LiveSession.id == LiveRegistration.session_id)
        .join(Trainer, Trainer.id == LiveSession.trainer_id)
        .join(Path, Path.id == LiveSession.path_id)
    )


def _upcoming_query(account_id: int, now: datetime) -> Select[tuple[Any, ...]]:
    """Registered sessions that have not ended, soonest first."""
    return (
        _registered()
        .where(LiveRegistration.account_id == account_id, _ends_at() > now)
        .order_by(LiveSession.starts_at, LiveSession.slug)
    )


def _recordings_query(account_id: int, now: datetime) -> Select[tuple[Any, ...]]:
    """Registered sessions that ended and have a recording, newest first."""
    return (
        _registered()
        .where(
            LiveRegistration.account_id == account_id,
            _ends_at() <= now,
            LiveSession.recording_url.is_not(None),
        )
        .order_by(LiveSession.starts_at.desc(), LiveSession.slug)
    )


def list_registrations(session: Session, account_id: int, page: PageParams) -> MyLiveSessionsPage:
    """The account's registered, not ended sessions, with the join link when it is open."""
    now = clock.now()
    return _page(session, _upcoming_query(account_id, now), page, now, with_join=True)


def list_recordings(session: Session, account_id: int, page: PageParams) -> MyLiveSessionsPage:
    """Registered sessions that ended with a recording ("recordings you missed", CONTEXT)."""
    now = clock.now()
    return _page(session, _recordings_query(account_id, now), page, now, with_join=False)


def next_registered_session(session: Session, account_id: int) -> MyLiveSession | None:
    """The soonest registered session that has not ended, or None (used by the dashboard)."""
    now = clock.now()
    row = session.execute(_upcoming_query(account_id, now).limit(1)).first()
    return _card(row, now, with_join=True) if row is not None else None


def count_live_badge(session: Session, account_id: int) -> int:
    """Registered sessions not ended that start within the next 24 hours."""
    now = clock.now()
    return (
        session.scalar(
            select(func.count())
            .select_from(LiveRegistration)
            .join(LiveSession, LiveSession.id == LiveRegistration.session_id)
            .where(
                LiveRegistration.account_id == account_id,
                _ends_at() > now,
                LiveSession.starts_at <= now + BADGE_WINDOW,
            )
        )
        or 0
    )


def _page(
    session: Session, query: Select[Any], page: PageParams, now: datetime, *, with_join: bool
) -> MyLiveSessionsPage:
    """Run `query` as one page plus its total, building cards as of `now`."""
    total = session.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    rows = session.execute(query.limit(page.limit).offset(page.offset)).all()
    return MyLiveSessionsPage(
        items=[_card(row, now, with_join=with_join) for row in rows],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


def _card(row: Any, now: datetime, *, with_join: bool) -> MyLiveSession:
    """Build one card; the join link is revealed only while `can_join` holds."""
    open_now = with_join and can_join(row.starts_at, row.duration_minutes, now)
    return MyLiveSession(
        slug=row.slug,
        title=Localized(ar=row.title_ar, en=row.title_en),
        starts_at=row.starts_at,
        ends_at=row.starts_at + timedelta(minutes=row.duration_minutes),
        duration_minutes=row.duration_minutes,
        platform=row.platform,
        status=session_status(row.starts_at, row.duration_minutes, now),
        join_opens_at=row.starts_at - STARTING_SOON_WINDOW,
        join_url=row.join_url if open_now else None,
        has_recording=row.has_recording,
        trainer=MyLiveTrainer(
            slug=row.trainer_slug, name=Localized(ar=row.trainer_name_ar, en=row.trainer_name_en)
        ),
        path=LivePathRef(
            slug=row.path_slug, title=Localized(ar=row.path_title_ar, en=row.path_title_en)
        ),
    )
