"""The owner's rules as pure functions over a `Cohort`: stalled, flags, health bands, hints.

Rules come from spec "Health, attention and student rules" and design note `n_O01`.
"""

from dataclasses import dataclass
from datetime import date, datetime

from app.my_roadmap import unlocking
from app.owner_overview.cohort import Cohort, Student
from app.owner_overview.schemas import HealthState

STALLED_AFTER_DAYS = 10  # design note: n_O01 "did not open it for 10 days"
MIN_SAMPLE = 3  # fewer students than this is "not enough data"
GOOD_FROM = 70  # design legend: good 70% and over, watch 50 to 69, needs action under 50
WATCH_FROM = 50
UPDATE_BELOW = 50  # a level continues under 50% of those who reached it: needs an update


def percent_of(part: int, whole: int) -> int:
    """`part` as a whole percent, half rounded up; 0 when `whole` is 0."""
    return 0 if whole == 0 else (200 * part + whole) // (2 * whole)


@dataclass(frozen=True)
class Finished:
    """The last level a student finished, with its day."""

    slug: str
    depth: int
    at: datetime


def last_finished(cohort: Cohort, student: Student) -> Finished | None:
    """The latest completion; ties go to the later stop on the route, then the deeper level."""
    order = {node.slug: index for index, node in enumerate(cohort.graph.nodes)}
    found = [
        (at, order[slug], depth, slug)
        for slug, depths in student.completed.items()
        for depth, at in depths.items()
    ]
    if not found:
        return None
    at, _, depth, slug = max(found)
    return Finished(slug, depth, at)


def days_inactive(cohort: Cohort, student: Student) -> int | None:
    """Calendar days from the last completion to today; None when nothing was finished."""
    finished = last_finished(cohort, student)
    return None if finished is None else (cohort.today - cohort.day_of(finished.at)).days


def learner_state(student: Student) -> unlocking.LearnerState:
    """The student's completed depths, fork choices and effective target (Essentials if unset)."""
    return unlocking.LearnerState(
        {slug: frozenset(depths) for slug, depths in student.completed.items()},
        student.choices,
        student.target or 1,
    )


def progress_percent(cohort: Cohort, student: Student) -> int:
    """Progress toward the student's target, the same number the student sees."""
    return unlocking.percent(cohort.graph, learner_state(student))


def is_stalled(cohort: Cohort, student: Student) -> bool:
    """Finished a level, idle for 10 or more days and not finished with the path."""
    idle = days_inactive(cohort, student)
    if idle is None or idle < STALLED_AFTER_DAYS:
        return False
    return progress_percent(cohort, student) < 100


def completion_days(cohort: Cohort, student: Student) -> list[date]:
    """The Amman day of every level the student finished."""
    return [cohort.day_of(at) for depths in student.completed.values() for at in depths.values()]


def stop_state(started: int, essentials_share: int) -> HealthState:
    """`no_data` under 3 students, else good, watch or bad by the Essentials share."""
    if started < MIN_SAMPLE:
        return "no_data"
    if essentials_share >= GOOD_FROM:
        return "good"
    return "watch" if essentials_share >= WATCH_FROM else "bad"


def needs_update(sample: int, rate: int) -> bool:
    """A level loses learners when enough reached it and under half continue."""
    return sample >= MIN_SAMPLE and rate < UPDATE_BELOW
