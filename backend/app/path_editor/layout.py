"""Where a node sits: its step, its slot on the step and its map coordinates (pure functions).

Source: design note "comes after" and the glossary terms Step and Fork (CONTEXT.md). A topic's
step is one past its highest parent; a fork or milestone closes its parent's step from the last
slot. No database access here: `topics_service` loads the rows and stores what this decides.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.roadmap_map.models import MAX_COORDINATE

MAX_NODES = 60
SPECIAL_SLOT = 20  # a fork or milestone takes the last slot of its step
LAST_TOPIC_SLOT = SPECIAL_SLOT - 1
MAX_STEP = 200
COLUMN_GAP = 200
MIN_NODE_DISTANCE = 100


class LayoutError(Exception):
    """A layout rule refused the change; `code` is the API error code (422)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class LayoutNode:
    """A node as the layout sees it: its id, whether it is a fork or milestone, its parents
    and the slot it holds now (so existing nodes keep their slot when they can)."""

    id: int
    special: bool
    parents: tuple[int, ...]
    step: int
    position: int


def step_of(special: bool, parent_steps: Sequence[int]) -> int:
    """1 without parents; else the highest parent step, plus one for a topic."""
    if not parent_steps:
        return 1
    highest = max(parent_steps)
    return highest if special else highest + 1


def lowest_free_slot(taken: set[int]) -> int:
    """The lowest topic slot (1..19) not in `taken`; `step_full` when there is none."""
    for slot in range(1, LAST_TOPIC_SLOT + 1):
        if slot not in taken:
            return slot
    raise LayoutError("step_full")


def slot_for_new(special: bool, taken: set[int]) -> int:
    """The slot of a node added to a step: the last one for a fork or milestone."""
    if not special:
        return lowest_free_slot(taken)
    if SPECIAL_SLOT in taken:
        raise LayoutError("step_full")
    return SPECIAL_SLOT


def _in_dependency_order(nodes: Sequence[LayoutNode]) -> list[LayoutNode]:
    """Parents before children, ties by the slot held now; `would_cycle` if that is impossible."""
    by_id = {node.id: node for node in nodes}
    waiting = sorted(nodes, key=lambda node: (node.step, node.position, node.id))
    placed: set[int] = set()
    ordered: list[LayoutNode] = []
    while waiting:
        ready = next(
            (n for n in waiting if all(p in placed or p not in by_id for p in n.parents)), None
        )
        if ready is None:
            raise LayoutError("would_cycle")
        waiting.remove(ready)
        placed.add(ready.id)
        ordered.append(ready)
    return ordered


def assign_slots(nodes: Sequence[LayoutNode]) -> dict[int, tuple[int, int]]:
    """The (step, slot) of every node: steps follow the parents, a node that stays on its step
    keeps its slot when it is free, the others take the lowest free one."""
    steps: dict[int, int] = {}
    for node in _in_dependency_order(nodes):
        steps[node.id] = step_of(node.special, [steps[p] for p in node.parents if p in steps])
    taken: dict[int, set[int]] = {}
    slots: dict[int, tuple[int, int]] = {}
    movers: list[LayoutNode] = []
    for node in sorted(nodes, key=lambda n: (n.step, n.position, n.id)):
        step = steps[node.id]
        used = taken.setdefault(step, set())
        stays = node.step == step and (node.position == SPECIAL_SLOT) == node.special
        if stays and node.position not in used:
            used.add(node.position)
            slots[node.id] = (step, node.position)
        else:
            movers.append(node)
    for node in movers:
        step = steps[node.id]
        used = taken[step]
        slot = slot_for_new(node.special, used)
        used.add(slot)
        slots[node.id] = (step, slot)
    if any(step > MAX_STEP for step, _ in slots.values()):
        raise LayoutError("too_many_topics")
    return slots


def place_new_node(
    parent: tuple[int, int] | None, others: Sequence[tuple[int, int]]
) -> tuple[int, int] | None:
    """Coordinates of a new node: its parent's x plus 200 and the first y at or after the
    parent's y that is 100 or more from every node in that column band (clamped to 2000);
    None when the parent has no coordinates (the visitor's computed layout applies)."""
    if parent is None:
        return None
    x = min(parent[0] + COLUMN_GAP, MAX_COORDINATE)
    column = sorted(y for other_x, y in others if abs(other_x - x) < MIN_NODE_DISTANCE)
    y = parent[1]
    for taken_y in column:
        if abs(taken_y - y) < MIN_NODE_DISTANCE:
            y = taken_y + MIN_NODE_DISTANCE
    return x, min(y, MAX_COORDINATE)


def descendants(children: Mapping[int, Sequence[int]], start: int) -> set[int]:
    """Every node that comes after `start`, directly or through others."""
    seen: set[int] = set()
    stack = [start]
    while stack:
        for child in children.get(stack.pop(), ()):
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return seen
