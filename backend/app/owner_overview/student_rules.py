"""Pure rules about one student: flag, groups, route position, weekly activity, hint.

Rules come from spec "Health, attention and student rules" and design note `n_O02`.
"""

from datetime import timedelta

from app.my_roadmap import unlocking
from app.owner_overview import rules
from app.owner_overview.cohort import Cohort, Student
from app.owner_overview.schemas import OwnerTopicRef
from app.owner_overview.students_schemas import (
    OwnerStudentHint,
    OwnerStudentStop,
    StopState,
    StudentFlag,
)

ACTIVE_DAYS = 7  # a completion today or in the 6 days before
NEW_DAYS = 30  # an account created today or in the 29 days before
WEEKS = 8


def is_active(cohort: Cohort, student: Student) -> bool:
    """Finished a level in the last 7 Amman days."""
    idle = rules.days_inactive(cohort, student)
    return idle is not None and idle < ACTIVE_DAYS


def is_new(cohort: Cohort, student: Student) -> bool:
    """The account was created in the last 30 Amman days."""
    return (cohort.today - cohort.day_of(student.joined_at)).days < NEW_DAYS


def flag_of(cohort: Cohort, student: Student) -> StudentFlag:
    """The first of risk, new, active; steady otherwise."""
    if rules.is_stalled(cohort, student):
        return "risk"
    if is_new(cohort, student):
        return "new"
    return "active" if is_active(cohort, student) else "steady"


def weeks(cohort: Cohort, student: Student) -> list[int]:
    """Levels finished in each of the last 8 rolling 7-day windows, oldest first."""
    first = cohort.today - timedelta(days=WEEKS * 7 - 1)
    counts = [0] * WEEKS
    for day in rules.completion_days(cohort, student):
        if day >= first:
            counts[(day - first).days // 7] += 1
    return counts


def stops(cohort: Cohort, student: Student) -> list[OwnerStudentStop]:
    """One entry per counted topic in route order: done, the current one, or still to do."""
    visible = cohort.graph.at_depth(student.target or 1)
    counted = unlocking.counted_slugs(visible, student.choices)
    route = [node.slug for node in visible.nodes if node.slug in counted]
    done = {slug for slug in route if 1 in student.completed.get(slug, {})}
    current = _current(cohort, student, route, done)
    return [
        OwnerStudentStop(
            slug=slug, title=cohort.stops[slug].title, state=_state(slug, done, current)
        )
        for slug in route
    ]


def _state(slug: str, done: set[str], current: str | None) -> StopState:
    if slug in done:
        return "done"
    return "current" if slug == current else "todo"


def _current(cohort: Cohort, student: Student, route: list[str], done: set[str]) -> str | None:
    """The topic of the latest completion when not done, else the first not done after it."""
    finished = rules.last_finished(cohort, student)
    start = 0
    if finished is not None:
        if finished.slug in route and finished.slug not in done:
            return finished.slug
        if finished.slug in route:
            start = route.index(finished.slug) + 1
    return next((slug for slug in route[start:] if slug not in done), None)


def hint_for(cohort: Cohort, student: Student) -> OwnerStudentHint:
    """finished, stalled, not_started, quiet (no level in 7 days) or steady."""
    finished = rules.last_finished(cohort, student)
    if finished is None:
        return OwnerStudentHint(code="not_started", topic=None, depth=None, days=None)
    if rules.progress_percent(cohort, student) >= 100:
        return OwnerStudentHint(code="finished", topic=None, depth=None, days=None)
    if rules.is_stalled(cohort, student):
        code = "stalled"
    else:
        code = "steady" if is_active(cohort, student) else "quiet"
    return OwnerStudentHint(
        code=code,
        topic=OwnerTopicRef(slug=finished.slug, title=cohort.stops[finished.slug].title),
        depth=finished.depth,
        days=rules.days_inactive(cohort, student),
    )
