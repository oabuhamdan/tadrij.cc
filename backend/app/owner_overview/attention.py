"""The "Needs your attention" tiles: a list of source functions, one per kind.

Later items append a source (contributions to review, item 17); this item registers two.
"""

from collections.abc import Callable

from app.owner_overview import rules
from app.owner_overview.cohort import Cohort
from app.owner_overview.schemas import AttentionItem, LevelToUpdate, OwnerTopicRef, StopHealth

Source = Callable[[Cohort, list[StopHealth]], AttentionItem]


def levels_to_update(cohort: Cohort, health: list[StopHealth]) -> AttentionItem:
    """Count of levels that lose learners; the detail names the first (route order, shallowest)."""
    count = sum(1 for stop in health for level in stop.levels if level.needs_update)
    weak = next((stop for stop in health if stop.hint.code == "weak_level"), None)
    first = None
    if weak is not None and weak.hint.depth is not None:
        first = LevelToUpdate(
            topic=OwnerTopicRef(slug=weak.slug, title=weak.title),
            depth=weak.hint.depth,
            rate=weak.hint.rate or 0,
        )
    return AttentionItem(kind="levels_to_update", count=count, detail=first)


def students_stalled(cohort: Cohort, health: list[StopHealth]) -> AttentionItem:
    """How many students may stop soon (CONTEXT.md "Stalled student")."""
    count = sum(1 for student in cohort.students if rules.is_stalled(cohort, student))
    return AttentionItem(kind="students_stalled", count=count, detail=None)


SOURCES: list[Source] = [levels_to_update, students_stalled]


def build(cohort: Cohort, health: list[StopHealth]) -> list[AttentionItem]:
    """Every registered tile for the path."""
    return [source(cohort, health) for source in SOURCES]
