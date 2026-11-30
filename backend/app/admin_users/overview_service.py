"""Platform statistics for the admin overview (spec feature 4 `admin-overview`).

Days are calendar days in the platform time zone. The window is the last `days` days ending
today inclusive; the previous period is the `days` days before it.
"""

from collections import Counter
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session, aliased

from app.admin_users import users_service
from app.admin_users.schemas import (
    Attention,
    DailyPoint,
    Kpi,
    Overview,
    OverviewKpis,
    PathHealth,
    PathOwner,
    People,
)
from app.auth.models import Account
from app.core.i18n import Localized
from app.core.media import cover_url_or_none
from app.courses.models import Course, CourseEnrollment, CourseTopic, LessonCompletion
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

PATH_LIMIT = 20
"""Paths listed; the platform has few, and A03's table paginates beyond this."""


def overview(db: Session, days: int, now: datetime, zone: ZoneInfo) -> Overview:
    """The overview for the `days` days ending on `now`'s date in `zone`."""
    today = now.astimezone(zone).date()
    start = today - timedelta(days=days - 1)
    previous_start = start - timedelta(days=days)
    bounds = _Bounds(zone, previous_start, today)
    joined = _per_day(db, Account.created_at, bounds)
    tracked = _per_day(db, CourseEnrollment.tracked_at, bounds)
    finished = _per_day(db, LessonCompletion.finished_at, bounds)
    window = [start + timedelta(days=offset) for offset in range(days)]
    joined_series = _series(joined, window)
    total_accounts = db.scalar(select(func.count()).select_from(Account)) or 0
    before_window = total_accounts - sum(joined_series)
    kpis = OverviewKpis(
        accounts=Kpi(
            value=total_accounts,
            change=sum(joined_series),
            change_is_percent=False,
            series=_cumulative(joined_series, before_window),
        ),
        joined=_kpi(joined, window, previous_start),
        courses_tracked=_kpi(tracked, window, previous_start),
        lessons_finished=_kpi(finished, window, previous_start),
    )
    return Overview(
        days=days,
        today=today,
        kpis=kpis,
        daily=[
            DailyPoint(date=day, joined=joined[day], lessons_finished=finished[day])
            for day in window
        ],
        people=_people(db),
        paths=_paths(db),
        attention=Attention(courses_in_review=_courses_in_review(db)),
    )


class _Bounds:
    """The instants a per-day query covers: previous period start to the end of today."""

    def __init__(self, zone: ZoneInfo, first_day: date, last_day: date) -> None:
        self.zone_name = zone.key
        self.start = datetime.combine(first_day, time.min, tzinfo=zone)
        self.end = datetime.combine(last_day + timedelta(days=1), time.min, tzinfo=zone)


def _per_day(
    db: Session, column: InstrumentedAttribute[datetime], bounds: _Bounds
) -> Counter[date]:
    """Rows per local calendar day for `column` inside the bounds, in one query."""
    day = cast(func.timezone(bounds.zone_name, column), Date)
    statement = (
        select(day, func.count()).where(column >= bounds.start, column < bounds.end).group_by(day)
    )
    return Counter({row_day: count for row_day, count in db.execute(statement)})


def _series(per_day: Counter[date], days: Iterable[date]) -> list[int]:
    return [per_day[day] for day in days]


def _cumulative(series: list[int], base: int) -> list[int]:
    """Running total after each day, starting from `base` accounts before the window."""
    totals: list[int] = []
    running = base
    for count in series:
        running += count
        totals.append(running)
    return totals


def _percent_change(current: int, previous: int) -> int | None:
    """Integer percent against the previous period, rounded half up; None without one."""
    if previous == 0:
        return None
    return (200 * (current - previous) + previous) // (2 * previous)


def _kpi(per_day: Counter[date], window: list[date], previous_start: date) -> Kpi:
    """A card summing the window, compared with the same number of days before it."""
    series = _series(per_day, window)
    previous_days = [previous_start + timedelta(days=offset) for offset in range(len(window))]
    total = sum(series)
    change = _percent_change(total, sum(_series(per_day, previous_days)))
    return Kpi(value=total, change=change, change_is_percent=True, series=series)


def _people(db: Session) -> People:
    counts = users_service.role_counts(db)
    return People(
        students=counts.student, trainers=counts.trainer, owners=counts.owner, admins=counts.admin
    )


def _paths(db: Session) -> list[PathHealth]:
    """Paths with owner profile name and topic and course counts, in one query."""
    owner = aliased(Trainer)
    topics = (
        select(func.count())
        .select_from(Topic)
        .where(Topic.path_id == Path.id)
        .correlate(Path)
        .scalar_subquery()
    )
    courses = (
        select(func.count(func.distinct(Course.id)))
        .select_from(Course)
        .join(CourseTopic, CourseTopic.course_id == Course.id)
        .join(Topic, Topic.id == CourseTopic.topic_id)
        .where(Topic.path_id == Path.id, Course.status == "published")
        .correlate(Path)
        .scalar_subquery()
    )
    statement = (
        select(Path, owner.name_ar, owner.name_en, topics, courses)
        .outerjoin(owner, owner.id == Path.owner_id)
        .order_by(Path.display_order, Path.slug)
        .limit(PATH_LIMIT)
    )
    return [
        PathHealth(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            cover_url=cover_url_or_none(path.cover_url, f"path {path.slug}"),
            status=path.status,
            owner=None if name_ar is None else PathOwner(name=Localized(ar=name_ar, en=name_en)),
            topic_count=topic_count,
            published_course_count=course_count,
        )
        for path, name_ar, name_en, topic_count, course_count in db.execute(statement)
    ]


def _courses_in_review(db: Session) -> int:
    statement = select(func.count()).select_from(Course).where(Course.status == "in_review")
    return db.scalar(statement) or 0
