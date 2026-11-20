"""Live session rules: what is upcoming or past, how it is ordered, and the card it shows."""

import re
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Interval, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.live import calendar_file
from app.live.models import LiveSession
from app.live.schemas import Language, LiveSessionCard, PathRef, SessionTrainer, When
from app.live.states import session_status
from app.roadmaps.models import Path
from app.trainers import service as trainer_service
from app.trainers.models import SLUG_PATTERN, Trainer

MAX_SLUG_LENGTH = 64
MAX_PATH_FACETS = 50

_ends_at = LiveSession.starts_at + func.make_interval(
    0, 0, 0, 0, 0, LiveSession.duration_minutes, type_=Interval
)


def list_sessions(
    session: Session,
    when: When,
    path_slug: str | None,
    trainer_slug: str | None,
    page: PageParams,
) -> Page[LiveSessionCard]:
    """One page of sessions: `upcoming` (not yet ended, soonest first) or `past` (ended with a
    recording, newest first), optionally of one path or trainer. Two queries however many rows."""
    now = clock.now()
    if when == "upcoming":
        wanted = [_ends_at > now]
        order: tuple[Any, ...] = (LiveSession.starts_at, LiveSession.slug)
    else:
        wanted = [_ends_at <= now, LiveSession.recording_url.is_not(None)]
        order = (LiveSession.starts_at.desc(), LiveSession.slug)
    if path_slug is not None:
        wanted.append(Path.slug == path_slug)
    if trainer_slug is not None:
        wanted.append(Trainer.slug == trainer_slug)
    base = _joined(select(LiveSession, Path, Trainer)).where(*wanted)
    total = session.scalar(_joined(select(func.count(LiveSession.id))).where(*wanted))
    rows = session.execute(base.order_by(*order).limit(page.limit).offset(page.offset)).all()
    return Page[LiveSessionCard](
        items=[card(live, path, trainer, now) for live, path, trainer in rows],
        total=total or 0,
        limit=page.limit,
        offset=page.offset,
    )


def _joined(query: Any) -> Any:
    """Join a session query to its path and trainer."""
    return (
        query.select_from(LiveSession)
        .join(Path, Path.id == LiveSession.path_id)
        .join(Trainer, Trainer.id == LiveSession.trainer_id)
    )


def card(live: LiveSession, path: Path, trainer: Trainer, now: datetime) -> LiveSessionCard:
    """The card of a session as of `now`; no ids, join link or recording URL."""
    return LiveSessionCard(
        slug=live.slug,
        title=Localized(ar=live.title_ar, en=live.title_en),
        starts_at=live.starts_at,
        ends_at=live.starts_at + timedelta(minutes=live.duration_minutes),
        duration_minutes=live.duration_minutes,
        platform=live.platform,
        status=session_status(live.starts_at, live.duration_minutes, now),
        has_recording=live.recording_url is not None,
        path=PathRef(slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)),
        trainer=SessionTrainer(
            slug=trainer.slug,
            name=Localized(ar=trainer.name_ar, en=trainer.name_en),
            portrait=trainer.portrait,
            photo_url=trainer_service.photo_url(trainer),
        ),
    )


def list_session_paths(session: Session) -> list[PathRef]:
    """The live paths with at least one session, in the catalogue order (the filter chips)."""
    has_session = select(LiveSession.id).where(LiveSession.path_id == Path.id).exists()
    paths = session.scalars(
        select(Path)
        .where(Path.status == "live", has_session)
        .order_by(Path.display_order, Path.slug)
        .limit(MAX_PATH_FACETS)
    ).all()
    return [PathRef(slug=p.slug, title=Localized(ar=p.title_ar, en=p.title_en)) for p in paths]


def session_calendar_file(session: Session, slug: str, lang: Language) -> str:
    """The `.ics` text of the session with `slug`, or 404 `session_not_found`."""
    row = None
    if len(slug) <= MAX_SLUG_LENGTH and re.fullmatch(SLUG_PATTERN, slug):
        row = session.execute(
            select(LiveSession, Trainer)
            .join(Trainer, Trainer.id == LiveSession.trainer_id)
            .where(LiveSession.slug == slug)
        ).first()
    if row is None:
        raise ApiError(404, "session_not_found", "This session was not found.")
    live, trainer = row
    event = calendar_file.CalendarEvent(
        slug=live.slug,
        title=calendar_file.title_for(live.title_ar, live.title_en, lang),
        trainer_name=trainer.name_ar if lang == "ar" else trainer.name_en,
        platform=live.platform,
        starts_at=live.starts_at,
        ends_at=live.starts_at + timedelta(minutes=live.duration_minutes),
    )
    return calendar_file.build_ics(event, clock.now())
