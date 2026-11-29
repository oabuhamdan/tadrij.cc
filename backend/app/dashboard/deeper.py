"""The "Go deeper?" rule (design S02, note `n_S02`), on plain data."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Completion:
    """A level the learner completed."""

    topic: str
    depth: int
    completed_at: datetime


def choose(
    completions: list[Completion], written: set[tuple[str, int]], effective_target: int
) -> tuple[str, int] | None:
    """The `(topic, depth)` to suggest, or None.

    Topics are tried from the one completed most recently. A topic qualifies when the level
    after its deepest completed one is written and deeper than the effective target.
    """
    deepest: dict[str, int] = {}
    latest: dict[str, datetime] = {}
    for item in completions:
        deepest[item.topic] = max(deepest.get(item.topic, 0), item.depth)
        latest[item.topic] = max(latest.get(item.topic, item.completed_at), item.completed_at)
    for topic in sorted(latest, key=lambda t: (latest[t], t), reverse=True):
        depth = deepest[topic] + 1
        if depth > effective_target and (topic, depth) in written:
            return topic, depth
    return None
