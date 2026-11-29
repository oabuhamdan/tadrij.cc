"""The stop strip window: up to five nodes of the route around the current one (pure)."""

from dataclasses import dataclass

from app.dashboard.schemas import StopState

SIZE = 5  # design S02: five stops


@dataclass(frozen=True)
class WindowStop:
    """A route node in the window and its state."""

    slug: str
    state: StopState


def window(route: list[str], current: str | None) -> list[WindowStop]:
    """The strip for `route` (node slugs in route order, unchosen branches left out).

    The current node sits at index 2 when the route allows, clamped at both ends. Before it
    every stop is done; after it the first is next and the rest later. With no current node
    (everything done) the last five are all done.
    """
    if current is None or current not in route:
        return [WindowStop(slug, "done") for slug in route[-SIZE:]]
    index = route.index(current)
    start = max(0, min(index - 2, len(route) - SIZE))
    return [WindowStop(slug, _state(position, index)) for position, slug in _slice(route, start)]


def _slice(route: list[str], start: int) -> list[tuple[int, str]]:
    """`(position, slug)` pairs of the five nodes from `start`."""
    return list(enumerate(route))[start : start + SIZE]


def _state(position: int, current: int) -> StopState:
    if position < current:
        return "done"
    if position == current:
        return "current"
    return "next" if position == current + 1 else "later"
