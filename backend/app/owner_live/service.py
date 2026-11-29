"""Rules of the owner live-sessions API: schedule, edit, cancel, list (roadmap item 16)."""

import re
from collections.abc import Callable, Collection
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import ColumnElement, Interval, Select, case, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.media import InvalidUserUrlError, validate_user_url
from app.core.pagination import Page
from app.live import recordings
from app.live.models import LEVELS, LiveRegistration, LiveSession
from app.live.states import session_status
from app.owner_live.schemas import (
    OwnerLiveChangeBody,
    OwnerLiveOptions,
    OwnerLiveScheduleBody,
    OwnerLiveSession,
    OwnerLiveTopicOption,
    OwnerLiveTopicRef,
)
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Path, Topic

MAX_SLUG_LENGTH = 64
SLUG_UNIQUE_CONSTRAINT = "uq_live_sessions_slug"
_SLUG_ATTEMPTS = 5
_SLUG_WORDS = 47  # 64 - "-yyyy-mm-dd" (11) - room for "-99999" (6)
_PLATFORM_HOSTS: dict[str, tuple[str, ...]] = {
    "zoom": ("zoom.us",),
    "teams": ("teams.microsoft.com", "teams.live.com"),
}
_ends_at = LiveSession.starts_at + func.make_interval(
    0, 0, 0, 0, 0, LiveSession.duration_minutes, type_=Interval
)


def _refuse(status: int, code: str, message: str, field: str | None = None) -> ApiError:
    return ApiError(status, code, message, {field: code} if field else None)


# --- pure helpers -----------------------------------------------------------------------


def slug_for(title: str, start_date: date, taken: Collection[str]) -> str:
    """A unique slug: ASCII words of the title (else `session`) and the start date, then `-2`,
    `-3`... on collision; always matches `SLUG_PATTERN` and fits 64 characters."""
    words = "-".join(re.findall(r"[a-z0-9]+", title.lower()))[:_SLUG_WORDS].strip("-")
    base = f"{words or 'session'}-{start_date.isoformat()}"
    candidate, number = base, 1
    while candidate in taken:
        number += 1
        candidate = f"{base}-{number}"
    return candidate


def join_url_for(platform: str, url: str) -> str:
    """The normalized https link when its host belongs to the platform, else 422
    `invalid_url` (not a safe link) or `join_url_host_mismatch` (another platform's host)."""
    try:
        normalized = validate_user_url(url)
    except InvalidUserUrlError:
        raise _refuse(422, "invalid_url", "Enter a valid https link.", "join_url") from None
    host = urlsplit(normalized).hostname or ""
    if not any(host == base or host.endswith(f".{base}") for base in _PLATFORM_HOSTS[platform]):
        raise _refuse(
            422, "join_url_host_mismatch", "The link is not on this platform.", "join_url"
        )
    return normalized


def _instant(day: date, clock_time: time) -> datetime:
    """The instant of a local date and time in the platform zone."""
    return datetime.combine(day, clock_time, tzinfo=clock.zone()).astimezone(UTC)


# --- reads ------------------------------------------------------------------------------


def topic_options(session: Session, path_id: int) -> OwnerLiveOptions:
    """The path's `kind = topic` nodes in route order with their written levels; two queries."""
    topics = session.execute(
        select(Topic.id, Topic.slug, Topic.title_ar, Topic.title_en)
        .where(Topic.path_id == path_id, Topic.kind == "topic")
        .order_by(Topic.step, Topic.step_position)
    ).all()
    depths: dict[int, list[int]] = {}
    for topic_id, depth in session.execute(
        select(TopicLevel.topic_id, TopicLevel.depth)
        .join(Topic, Topic.id == TopicLevel.topic_id)
        .where(Topic.path_id == path_id, Topic.kind == "topic")
        .order_by(TopicLevel.depth)
    ):
        depths.setdefault(topic_id, []).append(depth)
    return OwnerLiveOptions(
        topics=[
            OwnerLiveTopicOption(
                slug=slug,
                title=Localized(ar=title_ar, en=title_en),
                levels=[LEVELS[d - 1] for d in depths.get(topic_id, [])],
            )
            for topic_id, slug, title_ar, title_en in topics
        ]
    )


def _views_query(where: list[ColumnElement[bool]], now: datetime) -> Select[Any]:
    """Sessions with their topic and registrations count in one statement, in list order."""
    registrations = (
        select(func.count(LiveRegistration.id))
        .where(LiveRegistration.session_id == LiveSession.id)
        .correlate(LiveSession)
        .scalar_subquery()
    )
    not_ended = _ends_at > now
    return (
        select(LiveSession, Topic.slug, Topic.title_ar, Topic.title_en, registrations)
        .outerjoin(Topic, Topic.id == LiveSession.topic_id)
        .where(*where)
        .order_by(
            case((not_ended, 0), else_=1),
            case((not_ended, LiveSession.starts_at)),
            LiveSession.starts_at.desc(),
            LiveSession.slug,
        )
    )


def _view(row: Any, now: datetime) -> OwnerLiveSession:
    live: LiveSession = row[0]
    topic_slug, topic_ar, topic_en, registrations = row[1], row[2], row[3], row[4]
    local = live.starts_at.astimezone(clock.zone())
    return OwnerLiveSession(
        slug=live.slug,
        title=Localized(ar=live.title_ar, en=live.title_en),
        starts_at=live.starts_at,
        ends_at=live.starts_at + timedelta(minutes=live.duration_minutes),
        date=local.date(),
        time=local.strftime("%H:%M"),
        duration_minutes=live.duration_minutes,
        platform=live.platform,
        join_url=live.join_url,
        status=session_status(live.starts_at, live.duration_minutes, now),
        registrations=registrations,
        has_recording=live.recording_url is not None,
        recording_url=live.recording_url,
        topic=None
        if topic_slug is None
        else OwnerLiveTopicRef(slug=topic_slug, title=Localized(ar=topic_ar, en=topic_en)),
        level=live.level,
    )


def list_sessions(
    session: Session, path_id: int, limit: int, offset: int, now: datetime
) -> Page[OwnerLiveSession]:
    """Sessions of the path: not yet ended first (soonest first), then ended (newest first).
    Two statements however many sessions."""
    where = [LiveSession.path_id == path_id]
    total = session.scalar(select(func.count(LiveSession.id)).where(*where)) or 0
    rows = session.execute(_views_query(where, now).limit(limit).offset(offset)).all()
    return Page[OwnerLiveSession](
        items=[_view(row, now) for row in rows], total=total, limit=limit, offset=offset
    )


def _one(session: Session, path_id: int, session_slug: str, now: datetime) -> OwnerLiveSession:
    where = [LiveSession.path_id == path_id, LiveSession.slug == session_slug]
    return _view(session.execute(_views_query(where, now)).one(), now)


# --- writes -----------------------------------------------------------------------------


def _find(session: Session, path_id: int, session_slug: str) -> LiveSession:
    """The session of this path, locked for the write; 404 `session_not_found` otherwise."""
    live = session.scalars(
        select(LiveSession)
        .where(LiveSession.path_id == path_id, LiveSession.slug == session_slug)
        .with_for_update()
    ).one_or_none()
    if live is None:
        raise _refuse(404, "session_not_found", "This session does not exist.")
    return live


def _refuse_ended(live: LiveSession, now: datetime) -> None:
    if now >= live.starts_at + timedelta(minutes=live.duration_minutes):
        raise _refuse(409, "session_ended", "This session has ended.")


def _choose_topic(
    session: Session, path_id: int, topic_slug: str | None, level: str | None
) -> tuple[int | None, str | None]:
    """The topic id and level to store; 422 `level_needs_topic`, `topic_not_found` or
    `level_not_available` when the choice does not fit the path."""
    if topic_slug is None:
        if level is not None:
            raise _refuse(422, "level_needs_topic", "Choose a topic for the level.", "level")
        return None, None
    topic_id = session.scalar(
        select(Topic.id).where(
            Topic.path_id == path_id, Topic.slug == topic_slug, Topic.kind == "topic"
        )
    )
    if topic_id is None:
        raise _refuse(422, "topic_not_found", "This topic is not on the path.", "topic")
    if level is not None:
        written = session.scalar(
            select(TopicLevel.id).where(
                TopicLevel.topic_id == topic_id, TopicLevel.depth == LEVELS.index(level) + 1
            )
        )
        if written is None:
            raise _refuse(422, "level_not_available", "This level is not written yet.", "level")
    return topic_id, level


def _check_future(starts_at: datetime, now: datetime) -> None:
    if starts_at <= now:
        raise _refuse(422, "starts_in_past", "Choose a time in the future.", "date")


def _taken_slugs(session: Session, title: str, day: date) -> set[str]:
    """Slugs already used by sessions with this title and day (the base slug as prefix)."""
    prefix = slug_for(title, day, ())
    return set(session.scalars(select(LiveSession.slug).where(LiveSession.slug.like(f"{prefix}%"))))


def _insert_with_free_slug(
    session: Session, body: OwnerLiveScheduleBody, build: Callable[[str], LiveSession]
) -> str:
    """Insert in a savepoint; when a concurrent create took the slug (unique index), re-read
    the taken slugs and take the next suffix, at most `_SLUG_ATTEMPTS` times, then 409."""
    for _ in range(_SLUG_ATTEMPTS):
        slug = slug_for(body.title, body.date, _taken_slugs(session, body.title, body.date))
        try:
            with session.begin_nested():
                session.add(build(slug))
                session.flush()
        except IntegrityError as error:
            if SLUG_UNIQUE_CONSTRAINT not in str(error.orig):
                raise
            continue
        return slug
    raise _refuse(409, "slug_conflict", "Another session was just scheduled; try again.")


def schedule(
    session: Session, path_id: int, body: OwnerLiveScheduleBody, now: datetime
) -> OwnerLiveSession:
    """Create a session of the path taught by the path's owner profile; validates the choice
    of topic and level, the platform link and that the start is in the future."""
    trainer_id = session.scalar(select(Path.owner_id).where(Path.id == path_id))
    if trainer_id is None:
        raise _refuse(409, "path_has_no_owner", "This path has no owner to teach the session.")
    topic_id, level = _choose_topic(session, path_id, body.topic, body.level)
    join_url = join_url_for(body.platform, body.join_url)
    starts_at = _instant(body.date, body.time)
    _check_future(starts_at, now)
    slug = _insert_with_free_slug(
        session,
        body,
        lambda slug: LiveSession(
            slug=slug,
            title_ar=body.title,
            title_en=body.title,
            starts_at=starts_at,
            duration_minutes=body.duration_minutes,
            platform=body.platform,
            join_url=join_url,
            trainer_id=trainer_id,
            path_id=path_id,
            topic_id=topic_id,
            level=level,
            created_at=now,
            updated_at=now,
        ),
    )
    return _one(session, path_id, slug, now)


def update(
    session: Session, path_id: int, session_slug: str, body: OwnerLiveChangeBody, now: datetime
) -> OwnerLiveSession:
    """Change only the fields sent; the slug, description and prep items stay. Moving the
    start needs a future time; changing the topic without a level drops the old level."""
    live = _find(session, path_id, session_slug)
    _refuse_ended(live, now)
    sent = body.model_fields_set
    _apply_topic(session, path_id, live, body)
    if "title" in sent and body.title is not None:
        live.title_ar = live.title_en = body.title
    if "duration_minutes" in sent and body.duration_minutes is not None:
        live.duration_minutes = body.duration_minutes
    platform = body.platform if body.platform is not None else live.platform
    if "join_url" in sent or "platform" in sent:
        url = body.join_url if body.join_url is not None else live.join_url
        live.join_url = join_url_for(platform, url)
        live.platform = platform
    if "date" in sent or "time" in sent:
        local = live.starts_at.astimezone(clock.zone())
        moved = _instant(body.date or local.date(), body.time or local.time().replace(tzinfo=None))
        _check_future(moved, now)
        live.starts_at = moved
    live.updated_at = now
    session.flush()
    return _one(session, path_id, live.slug, now)


def _apply_topic(
    session: Session, path_id: int, live: LiveSession, body: OwnerLiveChangeBody
) -> None:
    sent = body.model_fields_set
    if not sent & {"topic", "level"}:
        return
    topic_slug = body.topic if "topic" in sent else _current_topic_slug(session, live)
    level: str | None
    if "level" in sent:
        level = body.level
    else:
        level = live.level if topic_slug == _current_topic_slug(session, live) else None
    live.topic_id, live.level = _choose_topic(session, path_id, topic_slug, level)


def _current_topic_slug(session: Session, live: LiveSession) -> str | None:
    if live.topic_id is None:
        return None
    return session.scalar(select(Topic.slug).where(Topic.id == live.topic_id))


def cancel(session: Session, path_id: int, session_slug: str, now: datetime) -> None:
    """Delete an upcoming or live session with its prep items and registrations (cascade)."""
    live = _find(session, path_id, session_slug)
    _refuse_ended(live, now)
    session.execute(delete(LiveSession).where(LiveSession.id == live.id))


def recording_link(url: str) -> str:
    """The normalized https recording link when it is a supported video link whose embed host
    is allowed; else 422 `invalid_url` on `recording_url`. Same check as the public embed."""
    try:
        normalized = validate_user_url(url)
    except InvalidUserUrlError:
        raise _refuse(422, "invalid_url", "Enter a valid video link.", "recording_url") from None
    if recordings.embed_url(normalized) is None:
        raise _refuse(422, "invalid_url", "Enter a YouTube or Vimeo link.", "recording_url")
    return normalized


def set_recording(
    session: Session, path_id: int, session_slug: str, url: str, now: datetime
) -> OwnerLiveSession:
    """Store the recording link of an ended session (409 `session_not_ended` before the end);
    the same link again changes nothing."""
    live = _find(session, path_id, session_slug)
    if now < live.starts_at + timedelta(minutes=live.duration_minutes):
        raise _refuse(409, "session_not_ended", "The session has not ended yet.")
    link = recording_link(url)
    if live.recording_url != link:
        live.recording_url = link
        live.updated_at = now
        session.flush()
    return _one(session, path_id, live.slug, now)


def clear_recording(
    session: Session, path_id: int, session_slug: str, now: datetime
) -> OwnerLiveSession:
    """Remove the recording link; allowed at any time and when there is none."""
    live = _find(session, path_id, session_slug)
    if live.recording_url is not None:
        live.recording_url = None
        live.updated_at = now
        session.flush()
    return _one(session, path_id, live.slug, now)
