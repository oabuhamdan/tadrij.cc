"""Demo courses for dev and test databases (not production): `nour@tadrij.example` tracks
git-and-github (3 lessons finished), sql-for-data-analysis (2) and has finished
javascript-from-scratch (spec Decisions, design S04)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.service import account_with_email
from app.core.settings import get_settings
from app.courses.models import Course, CourseEnrollment, Lesson, LessonCompletion

DEPENDS_ON = ("auth", "courses")

EMAIL = "nour@tadrij.example"
JAVASCRIPT_COMPLETED_AT = datetime.fromisoformat("2026-10-16T12:00:00+03:00")
# (course slug, lessons finished, tracked at, completed at); finished lessons fall on 18-19 Oct.
TRACKED = (
    ("git-and-github", 3, datetime.fromisoformat("2026-10-10T10:00:00+03:00"), None),
    ("sql-for-data-analysis", 2, datetime.fromisoformat("2026-10-12T10:00:00+03:00"), None),
    (
        "javascript-from-scratch",
        None,
        datetime.fromisoformat("2026-10-01T10:00:00+03:00"),
        JAVASCRIPT_COMPLETED_AT,
    ),
)
FINISH_DAYS = (
    datetime.fromisoformat("2026-10-18T20:00:00+03:00"),
    datetime.fromisoformat("2026-10-19T20:00:00+03:00"),
)


def seed(session: Session) -> None:
    """Insert the demo tracking once; skips quietly when the account or a course is absent."""
    if get_settings().is_production:
        return
    account = account_with_email(session, EMAIL)
    if account is None:
        return
    for slug, finished, tracked_at, completed_at in TRACKED:
        course = session.scalars(select(Course).where(Course.slug == slug)).one_or_none()
        if course is None:
            continue
        session.execute(
            insert(CourseEnrollment)
            .values(
                account_id=account.id,
                course_id=course.id,
                tracked_at=tracked_at,
                completed_at=completed_at,
            )
            .on_conflict_do_nothing()
        )
        lessons = list(
            session.scalars(
                select(Lesson.id).where(Lesson.course_id == course.id).order_by(Lesson.position)
            )
        )
        count = len(lessons) if finished is None else finished
        for index, lesson_id in enumerate(lessons[:count]):
            at = completed_at if completed_at else FINISH_DAYS[index % len(FINISH_DAYS)]
            session.execute(
                insert(LessonCompletion)
                .values(account_id=account.id, lesson_id=lesson_id, finished_at=at)
                .on_conflict_do_nothing()
            )
