"""The admin's live schedule (A04): every session with its registrations count and state."""

from datetime import datetime, timedelta

from sqlalchemy import Interval, case, func, select
from sqlalchemy.orm import Session

from app.admin_courses.schemas import (
    AdminCourseTrainer,
    AdminLiveRow,
    LiveState,
    LiveWhen,
)
from app.core import clock
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.live.models import LiveRegistration, LiveSession
from app.roadmaps.models import Path
from app.trainers.models import Trainer

_ends_at = LiveSession.starts_at + func.make_interval(
    0, 0, 0, 0, 0, LiveSession.duration_minutes, type_=Interval
)
_registrations = (
    select(func.count(LiveRegistration.id))
    .where(LiveRegistration.session_id == LiveSession.id)
    .correlate(LiveSession)
    .scalar_subquery()
)


def list_live(session: Session, when: LiveWhen, page: PageParams) -> Page[AdminLiveRow]:
    """Upcoming (not yet ended) sessions soonest first, then ended ones newest first.

    Two statements however many rows: the page with its registration counts, and the total.
    """
    now = clock.now()
    wanted = {
        LiveWhen.all: [],
        LiveWhen.upcoming: [_ends_at > now],
        LiveWhen.ended: [_ends_at <= now],
    }[when]
    ended_last = case((_ends_at > now, 0), else_=1)
    upcoming_first = case((_ends_at > now, LiveSession.starts_at), else_=None)
    rows = session.execute(
        select(LiveSession, Trainer, Path.slug, _registrations)
        .join(Path, Path.id == LiveSession.path_id)
        .join(Trainer, Trainer.id == LiveSession.trainer_id)
        .where(*wanted)
        .order_by(ended_last, upcoming_first.asc(), LiveSession.starts_at.desc(), LiveSession.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count(LiveSession.id)).where(*wanted))
    return Page[AdminLiveRow](
        items=[
            _to_row(live, trainer, path_slug, count, now)
            for live, trainer, path_slug, count in rows
        ],
        total=total or 0,
        limit=page.limit,
        offset=page.offset,
    )


def _state(live: LiveSession, now: datetime) -> LiveState:
    """`today` is a session on the app clock's Amman day that has not ended; see `live.states`."""
    if now >= live.starts_at + timedelta(minutes=live.duration_minutes):
        return "ended_recorded" if live.recording_url else "ended_no_recording"
    return "today" if _same_day(live.starts_at, now) else "upcoming"


def _same_day(first: datetime, second: datetime) -> bool:
    zone = clock.zone()
    return first.astimezone(zone).date() == second.astimezone(zone).date()


def _to_row(
    live: LiveSession, trainer: Trainer, path_slug: str, registrations: int, now: datetime
) -> AdminLiveRow:
    return AdminLiveRow(
        slug=live.slug,
        title=Localized(ar=live.title_ar, en=live.title_en),
        starts_at=live.starts_at,
        duration_minutes=live.duration_minutes,
        platform=live.platform,
        trainer=AdminCourseTrainer(
            slug=trainer.slug, name=Localized(ar=trainer.name_ar, en=trainer.name_en)
        ),
        path_slug=path_slug,
        registrations=registrations,
        state=_state(live, now),
    )
