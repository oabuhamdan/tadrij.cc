"""Assembles the students list and one student's panel (O02) from the cohort and its rules."""

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.pagination import PageParams
from app.owner_overview import rules, student_rules
from app.owner_overview.cohort import Cohort, Student, load_cohort
from app.owner_overview.schemas import LastFinished, OwnerTopicRef
from app.owner_overview.students_schemas import (
    OwnerStudentCounts,
    OwnerStudentDetail,
    OwnerStudentPage,
    OwnerStudentRow,
    StudentGroup,
)

NEVER_ACTIVE = 1 << 30  # sorts a student with no completion after everyone
_GROUPS: tuple[StudentGroup, ...] = ("risk", "active", "new", "all")


def list_students(
    session: Session,
    path_id: int,
    params: PageParams,
    group: StudentGroup,
    query: str,
    now: datetime,
    zone: ZoneInfo,
) -> OwnerStudentPage:
    """One page of the students of a path, oldest last activity first, with the group counts."""
    cohort = load_cohort(session, path_id, now, zone)
    members = {name: [s for s in cohort.students if _in_group(cohort, s, name)] for name in _GROUPS}
    chosen = _matching(members[group], query)
    chosen.sort(key=lambda s: (_idle_key(cohort, s), s.id))
    page = chosen[params.offset : params.offset + params.limit]
    return OwnerStudentPage(
        items=[_row(cohort, student) for student in page],
        total=len(chosen),
        limit=params.limit,
        offset=params.offset,
        counts=OwnerStudentCounts(
            risk=len(members["risk"]),
            active=len(members["active"]),
            new=len(members["new"]),
            all=len(members["all"]),
        ),
    )


def get_student(
    session: Session, path_id: int, student_id: int, now: datetime, zone: ZoneInfo
) -> OwnerStudentDetail:
    """The side panel of one student of the path; 404 for anyone else (no oracle)."""
    cohort = load_cohort(session, path_id, now, zone)
    student = next((s for s in cohort.students if s.id == student_id), None)
    if student is None:
        raise ApiError(404, "student_not_found", "This student does not exist on this path.")
    weeks = student_rules.weeks(cohort, student)
    return OwnerStudentDetail(
        **_row(cohort, student).model_dump(),
        stops=student_rules.stops(cohort, student),
        weeks=weeks,
        active_weeks=sum(1 for count in weeks if count > 0),
        hint=student_rules.hint_for(cohort, student),
    )


def _in_group(cohort: Cohort, student: Student, group: StudentGroup) -> bool:
    """Groups overlap: a student may be both new and stalled; `all` holds everyone."""
    if group == "risk":
        return rules.is_stalled(cohort, student)
    if group == "active":
        return student_rules.is_active(cohort, student)
    if group == "new":
        return student_rules.is_new(cohort, student)
    return True


def _matching(students: list[Student], query: str) -> list[Student]:
    """Students whose name contains the stripped query, ignoring case; blank means all."""
    needle = query.strip().casefold()
    if not needle:
        return list(students)
    return [s for s in students if needle in s.name.casefold()]


def _idle_key(cohort: Cohort, student: Student) -> int:
    """Longest idle first; a student who never finished a level goes last."""
    idle = rules.days_inactive(cohort, student)
    return NEVER_ACTIVE if idle is None else -idle


def _row(cohort: Cohort, student: Student) -> OwnerStudentRow:
    """The table line of one student."""
    finished = rules.last_finished(cohort, student)
    return OwnerStudentRow(
        student_id=student.id,
        name=student.name,
        flag=student_rules.flag_of(cohort, student),
        last_finished=None
        if finished is None
        else LastFinished(
            topic=OwnerTopicRef(slug=finished.slug, title=cohort.stops[finished.slug].title),
            depth=finished.depth,
        ),
        target_depth=student.target or 1,
        percent=rules.progress_percent(cohort, student),
        last_activity_on=None if finished is None else cohort.day_of(finished.at),
        days_inactive=rules.days_inactive(cohort, student),
        joined_on=cohort.day_of(student.joined_at),
    )
