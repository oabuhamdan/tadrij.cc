"""Live session rules: what is upcoming or past, how it is ordered, and the card it shows."""

import logging
import re
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Interval, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.policies import CurrentAccount
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.media import InvalidUserUrlError, validate_user_url
from app.core.pagination import Page, PageParams
from app.live import calendar_file, recordings
from app.live.models import LiveRegistration, LiveSession, LiveSessionPrepItem
from app.live.schemas import (
    Language,
    LinkedTopic,
    LivePathRef,
    LiveSessionCard,
    LiveSessionDetail,
    RegistrationState,
    SessionLinked,
    SessionTrainer,
    SessionTrainerDetail,
    When,
)
from app.live.states import can_join, session_status
from app.roadmaps.models import Path, Topic
from app.roadmaps.service import PUBLIC_STATUSES
from app.trainers import service as trainer_service
from app.trainers.models import SLUG_PATTERN, Trainer

logger = logging.getLogger(__name__)

MAX_SLUG_LENGTH = 64
MAX_PATH_FACETS = 50
MAX_CALENDAR_DAYS = 62
MAX_CALENDAR_ROWS = 300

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


def list_calendar(session: Session, start: datetime, end: datetime) -> list[LiveSessionCard]:
    """Sessions with `start <= starts_at < end`, ordered `starts_at, slug`, one statement.
    design note: the calendar groups days in the viewer's zone, so the window is an instant range.
    A bad window (to not after from, or over 62 days) is 422 `validation_error`."""
    _check_window(start, end)
    now = clock.now()
    rows = session.execute(
        _joined(select(LiveSession, Path, Trainer))
        .where(LiveSession.starts_at >= start, LiveSession.starts_at < end)
        .order_by(LiveSession.starts_at, LiveSession.slug)
        .limit(MAX_CALENDAR_ROWS)
    ).all()
    return [card(live, path, trainer, now) for live, path, trainer in rows]


def _check_window(start: datetime, end: datetime) -> None:
    if end <= start:
        raise ApiError(422, "validation_error", "Some fields are invalid.", {"to": "invalid"})
    if end - start > timedelta(days=MAX_CALENDAR_DAYS):
        raise ApiError(422, "validation_error", "Some fields are invalid.", {"to": "too_long"})


def _joined(query: Any) -> Any:
    """Join a session query to its path and trainer; sessions of a draft path stay out (SEC-01)."""
    return (
        query.select_from(LiveSession)
        .join(Path, Path.id == LiveSession.path_id)
        .join(Trainer, Trainer.id == LiveSession.trainer_id)
        .where(Path.status.in_(PUBLIC_STATUSES))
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
        path=LivePathRef(slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)),
        trainer=SessionTrainer(
            slug=trainer.slug,
            name=Localized(ar=trainer.name_ar, en=trainer.name_en),
            portrait=trainer.portrait,
            photo_url=trainer_service.photo_url(trainer),
        ),
    )


def list_session_paths(session: Session) -> list[LivePathRef]:
    """The live paths with at least one session, in the catalogue order (the filter chips)."""
    has_session = select(LiveSession.id).where(LiveSession.path_id == Path.id).exists()
    paths = session.scalars(
        select(Path)
        .where(Path.status == "live", has_session)
        .order_by(Path.display_order, Path.slug)
        .limit(MAX_PATH_FACETS)
    ).all()
    return [LivePathRef(slug=p.slug, title=Localized(ar=p.title_ar, en=p.title_en)) for p in paths]


def session_calendar_file(session: Session, slug: str, lang: Language) -> str:
    """The `.ics` text of the session with `slug`, or 404 `session_not_found`."""
    row = None
    if len(slug) <= MAX_SLUG_LENGTH and re.fullmatch(SLUG_PATTERN, slug):
        row = session.execute(
            select(LiveSession, Trainer)
            .join(Trainer, Trainer.id == LiveSession.trainer_id)
            .join(Path, Path.id == LiveSession.path_id)
            .where(LiveSession.slug == slug, Path.status.in_(PUBLIC_STATUSES))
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


def _find_session(session: Session, slug: str, public_only: bool = True) -> LiveSession:
    """The session with `slug`; an unknown or malformed slug, or (with `public_only`) one of a
    draft path (not public yet, SEC-01), is 404 `session_not_found`."""
    live = None
    if len(slug) <= MAX_SLUG_LENGTH and re.fullmatch(SLUG_PATTERN, slug):
        query = select(LiveSession).where(LiveSession.slug == slug)
        if public_only:
            query = query.join(Path, Path.id == LiveSession.path_id).where(
                Path.status.in_(PUBLIC_STATUSES)
            )
        live = session.scalars(query).one_or_none()
    if live is None:
        raise ApiError(404, "session_not_found", "This session was not found.")
    return live


def get_session_detail(
    session: Session, slug: str, viewer: CurrentAccount | None, now: datetime
) -> LiveSessionDetail:
    """The session page for `slug` as `viewer` (None = visitor) sees it at `now`. A fixed
    number of queries: the session with path, trainer and topic, prep items, owned paths and
    the viewer's registration."""
    live = _find_session(session, slug)
    path = session.get_one(Path, live.path_id)
    trainer = session.get_one(Trainer, live.trainer_id)
    topic = session.get_one(Topic, live.topic_id) if live.topic_id is not None else None
    base = card(live, path, trainer, now)
    ended = base.status == "ended"
    recording = _recording_url(live) if ended else None
    prep = session.execute(
        select(LiveSessionPrepItem.text_ar, LiveSessionPrepItem.text_en)
        .where(LiveSessionPrepItem.session_id == live.id)
        .order_by(LiveSessionPrepItem.position)
    ).all()
    return LiveSessionDetail(
        **base.model_dump(exclude={"trainer"}),
        description=_description(live),
        prepare=[Localized(ar=ar, en=en) for ar, en in prep],
        linked=SessionLinked(
            path=base.path,
            topic=None
            if topic is None
            else LinkedTopic(
                slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
            ),
            level=live.level,
        ),
        trainer=SessionTrainerDetail(
            **base.trainer.model_dump(),
            role=Localized(ar=trainer.role_ar, en=trainer.role_en),
            owner_of=_owned_live_paths(session, trainer.id),
        ),
        recording_url=recording,
        recording_embed_url=recordings.embed_url(recording) if recording else None,
        viewer=None if viewer is None else _registration_state(session, live, viewer.id, now),
    )


def _description(live: LiveSession) -> Localized | None:
    if live.description_ar is None or live.description_en is None:
        return None
    return Localized(ar=live.description_ar, en=live.description_en)


def _owned_live_paths(session: Session, trainer_id: int) -> list[LivePathRef]:
    rows = session.scalars(
        select(Path)
        .where(Path.owner_id == trainer_id, Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(MAX_PATH_FACETS)
    ).all()
    return [LivePathRef(slug=p.slug, title=Localized(ar=p.title_ar, en=p.title_en)) for p in rows]


def _recording_url(live: LiveSession) -> str | None:
    """The stored recording URL re-validated as https; invalid is dropped and logged by slug."""
    if live.recording_url is None:
        return None
    try:
        return validate_user_url(live.recording_url)
    except InvalidUserUrlError:
        logger.warning("live session %s recording is not a valid https URL", live.slug)
        return None


def _join_url(live: LiveSession) -> str | None:
    """The stored join link re-validated as https; invalid is dropped and logged by slug."""
    try:
        return validate_user_url(live.join_url)
    except InvalidUserUrlError:
        logger.warning("live session %s join link is not a valid https URL", live.slug)
        return None


def _registration_state(
    session: Session, live: LiveSession, account_id: int, now: datetime
) -> RegistrationState:
    """Whether the account is registered; the join link only when registered and in the window."""
    registered = session.scalar(
        select(
            select(LiveRegistration.id)
            .where(
                LiveRegistration.session_id == live.id, LiveRegistration.account_id == account_id
            )
            .exists()
        )
    )
    return _state(live, bool(registered), now)


def _state(live: LiveSession, registered: bool, now: datetime) -> RegistrationState:
    """design note: the join link appears 10 minutes before the start and goes at the end."""
    open_now = registered and can_join(live.starts_at, live.duration_minutes, now)
    join = _join_url(live) if open_now else None
    return RegistrationState(registered=registered, join_url=join, can_join=join is not None)


def register(
    session: Session, slug: str, account_id: int, now: datetime
) -> tuple[RegistrationState, bool]:
    """Register the account for the session; returns the state and whether a row was created
    (idempotent). An ended session is 409 `session_ended`."""
    live = _find_session(session, slug)
    _refuse_if_ended(live, now)
    created = session.execute(
        insert(LiveRegistration)
        .values(session_id=live.id, account_id=account_id, created_at=now)
        .on_conflict_do_nothing(index_elements=["session_id", "account_id"])
        .returning(LiveRegistration.id)
    ).first()
    return _state(live, True, now), created is not None


def unregister(session: Session, slug: str, account_id: int, now: datetime) -> None:
    """Remove the account's own registration; idempotent. An ended session is 409. It works
    whatever the path's status, so a student can leave a session whose path went back to draft."""
    live = _find_session(session, slug, public_only=False)
    _refuse_if_ended(live, now)
    session.execute(
        delete(LiveRegistration).where(
            LiveRegistration.session_id == live.id, LiveRegistration.account_id == account_id
        )
    )


def _refuse_if_ended(live: LiveSession, now: datetime) -> None:
    if session_status(live.starts_at, live.duration_minutes, now) == "ended":
        raise ApiError(409, "session_ended", "This session has ended.")
