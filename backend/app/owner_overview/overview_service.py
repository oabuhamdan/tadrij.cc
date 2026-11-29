"""Assembles the owner overview (O01) from the cohort, the rules and the owner's live sessions."""

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.live.models import LiveRegistration, LiveSession
from app.owner_overview import attention, health, kpis, rules
from app.owner_overview.cohort import Cohort, load_cohort
from app.owner_overview.schemas import (
    AtRisk,
    AtRiskItem,
    EndedSession,
    LastFinished,
    OwnerOverview,
    OwnerTopicRef,
    PathHeader,
    SessionCard,
)
from app.roadmap_map.models import PathProfile
from app.roadmaps.models import Path, Topic

AT_RISK_SHOWN = 4  # design note: n_O01 lists the four longest idle


def get_overview(
    session: Session, path_id: int, days: int, now: datetime, zone: ZoneInfo
) -> OwnerOverview:
    """The overview of one path for the last `days` days; a fixed number of queries."""
    cohort = load_cohort(session, path_id, now, zone)
    stops = health.stops(cohort)
    path, reviewed = session.execute(
        select(Path, PathProfile.last_reviewed_on)
        .outerjoin(PathProfile, PathProfile.path_id == Path.id)
        .where(Path.id == path_id)
    ).one()
    return OwnerOverview(
        path=PathHeader(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            status=path.status,
            last_reviewed_on=reviewed,
        ),
        today=cohort.today,
        days=days,
        kpis=kpis.compute(cohort, days),
        attention=attention.build(cohort, stops),
        health=stops,
        at_risk=_at_risk(cohort),
        next_session=_next_session(session, cohort, path.owner_id),
        recent_ended_without_recording=_ended_without_recording(session, cohort, path.owner_id),
    )


def _at_risk(cohort: Cohort) -> AtRisk:
    """The stalled students, longest idle first (ties by id), at most four listed."""
    stalled = []
    for student in cohort.students:
        if not rules.is_stalled(cohort, student):
            continue
        finished = rules.last_finished(cohort, student)
        idle = rules.days_inactive(cohort, student)
        if finished is None or idle is None:
            continue
        stalled.append(
            AtRiskItem(
                student_id=student.id,
                name=student.name,
                last_finished=LastFinished(
                    topic=OwnerTopicRef(
                        slug=finished.slug, title=cohort.stops[finished.slug].title
                    ),
                    depth=finished.depth,
                ),
                days_inactive=idle,
            )
        )
    stalled.sort(key=lambda item: (-item.days_inactive, item.student_id))
    return AtRisk(total=len(stalled), items=stalled[:AT_RISK_SHOWN])


def _next_session(session: Session, cohort: Cohort, owner_id: int | None) -> SessionCard | None:
    """The owner's earliest upcoming session on the path with its registrations."""
    if owner_id is None:
        return None
    registered = (
        select(func.count())
        .select_from(LiveRegistration)
        .where(LiveRegistration.session_id == LiveSession.id)
        .scalar_subquery()
    )
    row = session.execute(
        select(LiveSession, registered, Topic.slug)
        .outerjoin(Topic, Topic.id == LiveSession.topic_id)
        .where(
            LiveSession.path_id == cohort.path_id,
            LiveSession.trainer_id == owner_id,
            LiveSession.starts_at >= cohort.now,
        )
        .order_by(LiveSession.starts_at, LiveSession.id)
        .limit(1)
    ).one_or_none()
    if row is None:
        return None
    live, count, topic_slug = row
    stop = cohort.stops.get(topic_slug) if topic_slug else None
    return SessionCard(
        slug=live.slug,
        title=Localized(ar=live.title_ar, en=live.title_en),
        starts_at=live.starts_at,
        platform=live.platform,
        registered=count,
        linked_topic=None if stop is None else OwnerTopicRef(slug=stop.slug, title=stop.title),
        needs_recording=False,
    )


def _ended_without_recording(
    session: Session, cohort: Cohort, owner_id: int | None
) -> EndedSession | None:
    """The owner's latest past session on the path that has no recording yet."""
    if owner_id is None:
        return None
    ends_at = LiveSession.starts_at + func.make_interval(
        0, 0, 0, 0, 0, LiveSession.duration_minutes
    )
    row = session.execute(
        select(LiveSession, ends_at)
        .where(
            LiveSession.path_id == cohort.path_id,
            LiveSession.trainer_id == owner_id,
            LiveSession.recording_url.is_(None),
            ends_at <= cohort.now,
        )
        .order_by(ends_at.desc(), LiveSession.id)
        .limit(1)
    ).one_or_none()
    if row is None:
        return None
    live, ended = row
    return EndedSession(
        slug=live.slug, title=Localized(ar=live.title_ar, en=live.title_en), ended_at=ended
    )
