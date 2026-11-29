"""The four headline numbers with their change and trend (spec "KPI rules").

The window is the last `days` Amman days ending today; the previous window is the `days` before.
Series are daily for 7 and 30 days and in 3-day buckets for 90 (30 points at most).
"""

from datetime import date, timedelta

from app.owner_overview import rules
from app.owner_overview.cohort import Cohort, Student
from app.owner_overview.schemas import Kpis, OwnerKpi

ACTIVE_DAYS = 7  # design: "active this week", whatever the period switch says
BUCKET_DAYS_FOR_QUARTER = 3
QUARTER = 90


def compute(cohort: Cohort, days: int) -> Kpis:
    """The overview's KPIs for the window of `days` days."""
    today = cohort.today
    start = today - timedelta(days=days - 1)
    buckets = _buckets(start, days)
    completions = [rules.completion_days(cohort, s) for s in cohort.students]
    return Kpis(
        students=_students(cohort, start, buckets),
        active=_active(cohort, completions, buckets),
        first_topic=_first_topic(cohort, start, buckets),
        levels_finished=_levels_finished(completions, start, days, buckets),
    )


def _buckets(start: date, days: int) -> list[tuple[date, date]]:
    """Consecutive (first day, last day) ranges that cover the window."""
    size = BUCKET_DAYS_FOR_QUARTER if days == QUARTER else 1
    return [
        (start + timedelta(days=i * size), start + timedelta(days=i * size + size - 1))
        for i in range(days // size)
    ]


def _students(cohort: Cohort, start: date, buckets: list[tuple[date, date]]) -> OwnerKpi:
    """Cohort size; change = accounts created in the window (join of the platform, not the path)."""
    joined = [cohort.day_of(s.joined_at) for s in cohort.students]
    return OwnerKpi(
        value=len(joined),
        change=sum(1 for day in joined if day >= start),
        change_kind="count",
        series=[sum(1 for day in joined if day <= last) for _, last in buckets],
    )


def _active(
    cohort: Cohort, completions: list[list[date]], buckets: list[tuple[date, date]]
) -> OwnerKpi:
    """Students with a completion in the last 7 days; change = their share of the cohort."""
    today = cohort.today
    week_start = today - timedelta(days=ACTIVE_DAYS - 1)
    value = sum(1 for days in completions if any(week_start <= d <= today for d in days))
    series = [
        sum(1 for days in completions if any(first <= d <= last for d in days))
        for first, last in buckets
    ]
    return OwnerKpi(
        value=value,
        change=rules.percent_of(value, len(cohort.students)),
        change_kind="share",
        series=series,
    )


def _first_topic_day(cohort: Cohort, student: Student, slug: str) -> date | None:
    """The day the student finished Essentials of the topic, or None."""
    at = student.completed.get(slug, {}).get(1)
    return None if at is None else cohort.day_of(at)


def _first_topic(cohort: Cohort, start: date, buckets: list[tuple[date, date]]) -> OwnerKpi:
    """Percent of students who finished Essentials of the first topic; change in points."""
    first = next((n.slug for n in cohort.graph.nodes if n.kind == "topic"), None)
    done = {
        s.id: None if first is None else _first_topic_day(cohort, s, first) for s in cohort.students
    }

    def percent_on(day: date) -> tuple[int, int]:
        """(percent, students who existed) at the end of `day`."""
        existing = [s for s in cohort.students if cohort.day_of(s.joined_at) <= day]
        finished = sum(1 for s in existing if (done[s.id] or date.max) <= day)
        return rules.percent_of(finished, len(existing)), len(existing)

    value = rules.percent_of(sum(1 for d in done.values() if d is not None), len(done))
    before, existed = percent_on(start - timedelta(days=1))
    return OwnerKpi(
        value=value,
        change=value - before if existed else None,
        change_kind="points",
        series=[percent_on(last)[0] for _, last in buckets],
    )


def _levels_finished(
    completions: list[list[date]], start: date, days: int, buckets: list[tuple[date, date]]
) -> OwnerKpi:
    """Levels finished in the window; change = percent against the previous window."""
    every = [day for days_of in completions for day in days_of]
    end = start + timedelta(days=days - 1)
    current = sum(1 for d in every if start <= d <= end)
    before = sum(1 for d in every if start - timedelta(days=days) <= d < start)
    change = None if before == 0 else (200 * (current - before) + before) // (2 * before)
    return OwnerKpi(
        value=current,
        change=change,
        change_kind="percent",
        series=[sum(1 for d in every if first <= d <= last) for first, last in buckets],
    )
