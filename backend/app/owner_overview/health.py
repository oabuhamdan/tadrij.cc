"""Path health: for each topic stop, who started it and who finished each level."""

from app.core.i18n import Localized
from app.owner_overview import rules
from app.owner_overview.cohort import Cohort
from app.owner_overview.schemas import HealthState, Hint, LevelHealth, StopHealth

DEPTHS = (1, 2, 3)


def stops(cohort: Cohort) -> list[StopHealth]:
    """One entry per `topic` stop in route order (forks and milestones are left out)."""
    result = []
    for node in cohort.graph.nodes:
        if node.kind != "topic":
            continue
        stop = cohort.stops[node.slug]
        completers = {
            depth: sum(1 for s in cohort.students if depth in s.completed.get(node.slug, {}))
            for depth in DEPTHS
        }
        started = sum(1 for s in cohort.students if s.completed.get(node.slug))
        result.append(_stop_health(node.slug, stop.title, stop.offered, started, completers))
    return result


def _stop_health(
    slug: str,
    title: Localized,
    offered: frozenset[int],
    started: int,
    completers: dict[int, int],
) -> StopHealth:
    """Judge one stop from its counts."""
    levels = []
    weak: tuple[int, int] | None = None
    for depth in DEPTHS:
        is_offered = depth in offered
        sample = started if depth == 1 else completers[depth - 1]
        rate = rules.percent_of(completers[depth], sample)
        loses = is_offered and rules.needs_update(sample, rate)
        if loses and weak is None:
            weak = (depth, rate)
        share = rules.percent_of(completers[depth], started) if is_offered else None
        levels.append(LevelHealth(depth=depth, offered=is_offered, share=share, needs_update=loses))
    essentials = rules.percent_of(completers[1], started)
    state = rules.stop_state(started, essentials)
    return StopHealth(
        slug=slug,
        title=title,
        started=started,
        essentials_share=essentials,
        state=state,
        levels=levels,
        hint=_hint(state, weak),
    )


def _hint(state: HealthState, weak: tuple[int, int] | None) -> Hint:
    """Rule-based hint code: no data, a weak level, or the band itself."""
    if state == "no_data":
        return Hint(code="no_data", depth=None, rate=None)
    if weak is not None:
        return Hint(code="weak_level", depth=weak[0], rate=weak[1])
    return Hint(code="healthy" if state == "good" else "watch", depth=None, rate=None)
