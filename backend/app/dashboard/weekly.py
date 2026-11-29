"""The weekly goal (CONTEXT.md "Weekly goal"): the week, what was learned in it, the saved hours.

Learned time is derived, never tracked (spec "Decisions"): hours of the levels completed in the
week plus the durations of the lessons finished in it.
"""

from datetime import datetime, time, timedelta, tzinfo

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import clock
from app.courses.models import Lesson, LessonCompletion
from app.dashboard.models import WeeklyGoal
from app.dashboard.schemas import Weekly
from app.my_roadmap.models import LevelCompletion
from app.roadmap_map.models import TopicLevel

DEFAULT_GOAL_HOURS = 6  # design S02: the radio starts on 6 hours
SATURDAY = 5  # `date.weekday()` of the first day of the week (live spec calendar)


def week_bounds(now: datetime, zone: tzinfo) -> tuple[datetime, datetime]:
    """The week containing `now`: Saturday 00:00 to next Saturday 00:00 in `zone`."""
    local = now.astimezone(zone)
    first_day = local.date() - timedelta(days=(local.weekday() - SATURDAY) % 7)
    next_first_day = first_day + timedelta(days=7)
    return (
        datetime.combine(first_day, time.min, tzinfo=zone),
        datetime.combine(next_first_day, time.min, tzinfo=zone),
    )


def learned_minutes(session: Session, account_id: int, start: datetime, end: datetime) -> int:
    """Minutes learned in `[start, end)`: completed level hours (60 minutes each) and lessons."""
    level_hours = session.scalar(
        select(func.coalesce(func.sum(TopicLevel.hours), 0))
        .select_from(LevelCompletion)
        .join(
            TopicLevel,
            (TopicLevel.topic_id == LevelCompletion.topic_id)
            & (TopicLevel.depth == LevelCompletion.depth),
        )
        .where(
            LevelCompletion.account_id == account_id,
            LevelCompletion.completed_at >= start,
            LevelCompletion.completed_at < end,
        )
    )
    lesson_seconds = session.scalar(
        select(func.coalesce(func.sum(Lesson.duration_seconds), 0))
        .select_from(LessonCompletion)
        .join(Lesson, Lesson.id == LessonCompletion.lesson_id)
        .where(
            LessonCompletion.account_id == account_id,
            LessonCompletion.finished_at >= start,
            LessonCompletion.finished_at < end,
        )
    )
    return int(level_hours or 0) * 60 + int(lesson_seconds or 0) // 60


def weekly_of(session: Session, account_id: int) -> Weekly:
    """The account's goal (6 and not saved when it never chose) with this week's learned time."""
    start, end = week_bounds(clock.now(), clock.zone())
    saved_hours = session.scalar(
        select(WeeklyGoal.hours).where(WeeklyGoal.account_id == account_id)
    )
    return Weekly(
        goal_hours=DEFAULT_GOAL_HOURS if saved_hours is None else saved_hours,
        saved=saved_hours is not None,
        learned_minutes=learned_minutes(session, account_id, start, end),
        ends_at=end,
    )


def save_goal(session: Session, account_id: int, hours: int) -> Weekly:
    """Save the account's weekly goal (a second save replaces it) and return the week."""
    session.execute(
        insert(WeeklyGoal)
        .values(account_id=account_id, hours=hours, updated_at=clock.now())
        .on_conflict_do_update(
            index_elements=[WeeklyGoal.account_id],
            set_={"hours": hours, "updated_at": clock.now()},
        )
    )
    return weekly_of(session, account_id)
