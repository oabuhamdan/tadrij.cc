"""The unlocking rules on plain data: node states, counted topics, percent, "Continue".

Pure: no session, no clock. `service.py` loads the data and calls these. Rules come from the
spec "Decisions" of roadmap item 7 and design notes `n_unlock` (node fills on Essentials) and
`n_depth` (the target never changes what is completed).
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Literal

from app.roadmap_map.depth_trail import bypass_hidden

State = Literal["locked", "available", "done"]


@dataclass(frozen=True)
class GraphNode:
    """One node of a path; `comes_after` holds the slugs it follows."""

    slug: str
    kind: str  # "topic" | "fork" | "milestone"
    available_levels: int
    comes_after: tuple[str, ...]
    from_depth: int = 1  # depth-maps: the shallowest depth at which a topic is on the map


@dataclass(frozen=True)
class PathGraph:
    """The nodes of one path in route order (step, then step position)."""

    nodes: tuple[GraphNode, ...]

    def at_depth(self, target: int) -> "PathGraph":
        """The graph a learner with this target depth walks: topics that appear from a deeper
        depth are left out and their neighbours joined (design: depth-maps). The same graph
        when nothing is hidden, so a path without differences behaves as before."""
        hidden = {n.slug for n in self.nodes if n.from_depth > target}
        if not hidden:
            return self
        trail = bypass_hidden(
            [n.slug for n in self.nodes], {n.slug: n.comes_after for n in self.nodes}, hidden
        )
        return PathGraph(
            tuple(replace(n, comes_after=trail[n.slug]) for n in self.nodes if n.slug in trail)
        )

    def node(self, slug: str) -> GraphNode | None:
        """The node with this slug, or None."""
        return next((n for n in self.nodes if n.slug == slug), None)

    def successors(self) -> dict[str, list[str]]:
        """For each slug, the nodes that come directly after it, in route order."""
        result: dict[str, list[str]] = {n.slug: [] for n in self.nodes}
        for node in self.nodes:
            for before in node.comes_after:
                result[before].append(node.slug)
        return result

    def descendants(self, slug: str) -> set[str]:
        """Every node reachable after `slug`, not including it."""
        successors = self.successors()
        seen: set[str] = set()
        pending = list(successors[slug])
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(successors[current])
        return seen


@dataclass(frozen=True)
class LearnerState:
    """What a learner has done: completed depth numbers per topic, the branch chosen at each
    fork (fork slug -> head slug) and the effective target depth number (1..3)."""

    completed: Mapping[str, frozenset[int]]
    choices: Mapping[str, str]
    target: int


@dataclass(frozen=True)
class Next:
    """Where "Continue" leads: a node and the depth number to open (None for a fork)."""

    slug: str
    depth: int | None


def unchosen_only(graph: PathGraph, choices: Mapping[str, str]) -> set[str]:
    """Nodes that sit only on an unchosen branch (a branch is a fork's successor plus what is
    reachable from it and not from another successor of that fork). With no choice yet the
    first head in route order is the chosen one."""
    successors = graph.successors()
    excluded: set[str] = set()
    for node in graph.nodes:
        heads = successors[node.slug] if node.kind == "fork" else []
        if len(heads) < 2:
            continue
        chosen = choices.get(node.slug, heads[0])
        reach = {head: {head} | graph.descendants(head) for head in heads}
        for head in heads:
            if head == chosen:
                continue
            others = set().union(*(reach[o] for o in heads if o != head))
            excluded |= reach[head] - others
    return excluded


def counted_slugs(graph: PathGraph, choices: Mapping[str, str]) -> set[str]:
    """Topics that count toward progress: all except those only on an unchosen branch."""
    excluded = unchosen_only(graph, choices)
    return {n.slug for n in graph.nodes if n.kind == "topic" and n.slug not in excluded}


def node_states(graph: PathGraph, learner: LearnerState) -> dict[str, State]:
    """The state of every node. A topic is `done` once its Essentials is complete; a fork once
    chosen; a milestone once everything it needs is done. Otherwise `available` when every
    needed predecessor is done and `locked` if not (a node only on an unchosen branch is
    `locked` unless already done)."""
    graph = graph.at_depth(learner.target)
    excluded = unchosen_only(graph, learner.choices)
    states: dict[str, State] = {}

    def state_of(slug: str) -> State:
        if slug in states:
            return states[slug]
        node = graph.node(slug)
        assert node is not None
        states[slug] = _state(node, slug in excluded)
        return states[slug]

    def _state(node: GraphNode, off_route: bool) -> State:
        if node.kind == "topic" and 1 in learner.completed.get(node.slug, frozenset()):
            return "done"
        if node.kind == "fork" and node.slug in learner.choices:
            return "done"
        if off_route:
            return "locked"
        needed = [p for p in node.comes_after if p not in excluded]
        if not all(state_of(p) == "done" for p in needed):
            return "locked"
        return "done" if node.kind == "milestone" else "available"

    for node in graph.nodes:
        state_of(node.slug)
    return states


def _cap(node: GraphNode, target: int) -> int:
    """How many levels of the topic count toward the target."""
    return min(target, node.available_levels)


def _tally(graph: PathGraph, learner: LearnerState) -> tuple[int, int]:
    """(levels completed, levels that count) toward the learner's target."""
    graph = graph.at_depth(learner.target)
    counted = counted_slugs(graph, learner.choices)
    total = done = 0
    for node in graph.nodes:
        if node.slug not in counted:
            continue
        cap = _cap(node, learner.target)
        total += cap
        done += sum(1 for d in learner.completed.get(node.slug, frozenset()) if d <= cap)
    return done, total


def percent(graph: PathGraph, learner: LearnerState) -> int:
    """Progress toward the target, 0..100, half rounded up; 0 when no level counts."""
    done, total = _tally(graph, learner)
    return 0 if total == 0 else (200 * done + total) // (2 * total)


def is_complete(graph: PathGraph, learner: LearnerState) -> bool:
    """True when every level that counts toward the target is completed (exactly: a rounded
    100% is not enough) and at least one counts."""
    done, total = _tally(graph, learner)
    return total > 0 and done == total


def continue_target(graph: PathGraph, learner: LearnerState) -> Next | None:
    """The first counted, unlocked node in route order that is not finished at the target: a
    fork without a choice, or a topic with a level up to the target not completed."""
    graph = graph.at_depth(learner.target)
    counted = counted_slugs(graph, learner.choices)
    states = node_states(graph, learner)
    for node in graph.nodes:
        if states[node.slug] == "locked":
            continue
        if node.kind == "fork" and node.slug not in learner.choices:
            return Next(node.slug, None)
        if node.slug not in counted:
            continue
        done = learner.completed.get(node.slug, frozenset())
        missing = [d for d in range(1, _cap(node, learner.target) + 1) if d not in done]
        if missing:
            return Next(node.slug, missing[0])
    return None
