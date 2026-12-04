"""My roadmap rules: load a learner's state, check an action against the unlocking rules,
write it and answer with the new progress. Reads use a fixed number of queries."""

import logging
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import clock
from app.my_roadmap import unlocking
from app.my_roadmap.models import ForkChoice, LevelCompletion
from app.my_roadmap.schemas import ContinueTarget, ForkProgress, NodeProgress, Progress
from app.onboarding.models import PathTarget
from app.onboarding.schemas import Depth
from app.roadmap_map.models import TopicLevel, TopicLink
from app.roadmaps.models import Path, Topic

logger = logging.getLogger(__name__)


class Refusal(StrEnum):
    """Why an action was refused; the router turns each into its HTTP error."""

    topic_not_found = "topic_not_found"
    topic_not_at_depth = "topic_not_at_depth"
    level_not_found = "level_not_found"
    topic_locked = "topic_locked"
    previous_level_missing = "previous_level_missing"
    later_level_done = "later_level_done"
    next_topic_started = "next_topic_started"
    fork_locked = "fork_locked"
    invalid_choice = "invalid_choice"


@dataclass(frozen=True)
class Loaded:
    """One learner's view of one path: graph, learner state, saved target and topic ids."""

    path: Path
    graph: unlocking.PathGraph
    learner: unlocking.LearnerState
    target: Depth | None
    topic_ids: dict[str, int]

    @property
    def visible(self) -> unlocking.PathGraph:
        """The graph at the learner's effective target: topics that appear from a deeper depth
        are left out (depth-maps)."""
        return self.graph.at_depth(self.learner.target)


def load(session: Session, account_id: int, path: Path) -> Loaded:
    """Read the path, the learner's completions, choices and target in six queries."""
    return load_many(session, account_id, [path])[0]


def load_many(session: Session, account_id: int, paths: list[Path]) -> list[Loaded]:
    """`load` for several paths in the same six queries (the dashboard lists many paths)."""
    ids = [path.id for path in paths]
    topics_by_path: dict[int, list[Any]] = {i: [] for i in ids}
    slug_of: dict[int, str] = {}
    for row in session.execute(
        select(Topic.id, Topic.path_id, Topic.slug, Topic.kind, Topic.from_depth)
        .where(Topic.path_id.in_(ids))
        .order_by(Topic.path_id, Topic.step, Topic.step_position)
    ):
        topics_by_path[row.path_id].append(row)
        slug_of[row.id] = row.slug
    after: dict[int, list[str]] = {row.id: [] for rows in topics_by_path.values() for row in rows}
    for topic_id, after_id in session.execute(
        select(TopicLink.topic_id, TopicLink.after_topic_id)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .where(Topic.path_id.in_(ids))
    ):
        after[topic_id].append(slug_of[after_id])
    level_counts = {
        topic_id: count
        for topic_id, count in session.execute(
            select(TopicLevel.topic_id, func.count())
            .join(Topic, Topic.id == TopicLevel.topic_id)
            .where(Topic.path_id.in_(ids))
            .group_by(TopicLevel.topic_id)
        )
    }
    completed: dict[int, set[int]] = {}
    for topic_id, depth in session.execute(
        select(LevelCompletion.topic_id, LevelCompletion.depth)
        .join(Topic, Topic.id == LevelCompletion.topic_id)
        .where(LevelCompletion.account_id == account_id, Topic.path_id.in_(ids))
    ):
        completed.setdefault(topic_id, set()).add(depth)
    choices = {
        fork_id: chosen_id
        for fork_id, chosen_id in session.execute(
            select(ForkChoice.fork_topic_id, ForkChoice.chosen_topic_id)
            .join(Topic, Topic.id == ForkChoice.fork_topic_id)
            .where(ForkChoice.account_id == account_id, Topic.path_id.in_(ids))
        )
    }
    saved = {
        path_id: Depth.from_number(number)
        for path_id, number in session.execute(
            select(PathTarget.path_id, PathTarget.depth).where(
                PathTarget.account_id == account_id, PathTarget.path_id.in_(ids)
            )
        )
    }
    return [
        _loaded(path, topics_by_path[path.id], after, level_counts, completed, choices, saved)
        for path in paths
    ]


def _loaded(
    path: Path,
    topics: list[Any],
    after: dict[int, list[str]],
    level_counts: dict[int, int],
    completed: dict[int, set[int]],
    choices: dict[int, int],
    saved: dict[int, Depth],
) -> Loaded:
    """Assemble one path's `Loaded` from the shared query results (slugs are per path)."""
    target = saved.get(path.id)
    graph = unlocking.PathGraph(
        tuple(
            unlocking.GraphNode(
                row.slug,
                row.kind,
                level_counts.get(row.id, 0),
                tuple(after[row.id]),
                row.from_depth,
            )
            for row in topics
        )
    )
    slug_of = {row.id: row.slug for row in topics}
    learner = unlocking.LearnerState(
        {slug_of[i]: frozenset(completed[i]) for i in slug_of if i in completed},
        {slug_of[i]: slug_of[choices[i]] for i in slug_of if i in choices},
        (target or Depth.essentials).number,
    )
    return Loaded(path, graph, learner, target, {row.slug: row.id for row in topics})


def progress_of(loaded: Loaded) -> Progress:
    """The progress answer for a loaded state.

    Topics that appear from a deeper depth than the learner's target stay in the list with
    `hidden` set: they are never counted and never block anything, and their completions are
    kept (depth-maps).
    """
    graph, learner = loaded.visible, loaded.learner
    states = unlocking.node_states(graph, learner)
    counted = unlocking.counted_slugs(graph, learner.choices)
    heads = graph.successors()
    following = unlocking.continue_target(loaded.graph, learner)
    shown = {node.slug for node in graph.nodes}

    def entry(node: unlocking.GraphNode) -> NodeProgress:
        done = sorted(learner.completed.get(node.slug, ()))
        hidden = node.slug not in shown
        state: unlocking.State = "locked" if hidden else states[node.slug]
        return NodeProgress(
            slug=node.slug,
            state="done" if hidden and 1 in done else state,
            completed_depths=[Depth.from_number(d) for d in done],
            counted=node.slug in counted,
            hidden=hidden,
        )

    return Progress(
        target=loaded.target,
        effective_target=Depth.from_number(learner.target),
        percent=unlocking.percent(loaded.graph, learner),
        nodes=[entry(node) for node in loaded.graph.nodes],
        forks=[
            ForkProgress(
                fork=node.slug, chosen=learner.choices.get(node.slug), branches=heads[node.slug]
            )
            for node in graph.nodes
            if node.kind == "fork"
        ],
        next=None
        if following is None
        else ContinueTarget(
            slug=following.slug,
            depth=None if following.depth is None else Depth.from_number(following.depth),
        ),
    )


def progress(session: Session, account_id: int, path: Path) -> Progress:
    """The learner's progress on a live path."""
    return progress_of(load(session, account_id, path))


def _topic(loaded: Loaded, slug: str, depth: Depth) -> Refusal | unlocking.GraphNode:
    """The topic node of a level address, or why it does not exist."""
    node = loaded.graph.node(slug)
    if node is None or node.kind != "topic":
        return Refusal.topic_not_found
    if loaded.visible.node(slug) is None:
        return Refusal.topic_not_at_depth
    if depth.number > node.available_levels:
        return Refusal.level_not_found
    return node


def _with_completed(loaded: Loaded, slug: str, depths: frozenset[int]) -> Loaded:
    completed = {**loaded.learner.completed, slug: depths}
    return replace(loaded, learner=replace(loaded.learner, completed=completed))


def complete_level(
    session: Session, account_id: int, path: Path, slug: str, depth: Depth
) -> Progress | Refusal:
    """Complete a level: in order, only in an unlocked topic, only if written. Repeating keeps
    the first `completed_at`."""
    loaded = load(session, account_id, path)
    node = _topic(loaded, slug, depth)
    if isinstance(node, Refusal):
        return node
    done = loaded.learner.completed.get(slug, frozenset())
    if depth.number in done:
        return progress_of(loaded)
    if unlocking.node_states(loaded.graph, loaded.learner)[slug] == "locked":
        return Refusal.topic_locked
    if depth.number > 1 and depth.number - 1 not in done:
        return Refusal.previous_level_missing
    session.execute(
        insert(LevelCompletion)
        .values(
            account_id=account_id,
            topic_id=loaded.topic_ids[slug],
            depth=depth.number,
            completed_at=clock.now(),
        )
        .on_conflict_do_nothing()
    )
    logger.info("my_roadmap.level_completed path=%s topic=%s depth=%s", path.slug, slug, depth)
    return progress_of(_with_completed(loaded, slug, done | {depth.number}))


def _started_after(loaded: Loaded, slug: str) -> bool:
    """True when a node after `slug` has a completion or a fork choice."""
    later = loaded.visible.descendants(slug)
    return any(loaded.learner.completed.get(s) or s in loaded.learner.choices for s in later)


def undo_level(
    session: Session, account_id: int, path: Path, slug: str, depth: Depth
) -> Progress | Refusal:
    """Undo a level; a no-op when it is not completed, refused when a deeper level of the
    topic is completed or (for Essentials) a later node was started."""
    loaded = load(session, account_id, path)
    node = _topic(loaded, slug, depth)
    if isinstance(node, Refusal):
        return node
    done = loaded.learner.completed.get(slug, frozenset())
    if depth.number not in done:
        return progress_of(loaded)
    if any(d > depth.number for d in done):
        return Refusal.later_level_done
    if depth.number == 1 and _started_after(loaded, slug):
        return Refusal.next_topic_started
    session.execute(
        delete(LevelCompletion).where(
            LevelCompletion.account_id == account_id,
            LevelCompletion.topic_id == loaded.topic_ids[slug],
            LevelCompletion.depth == depth.number,
        )
    )
    logger.info("my_roadmap.level_undone path=%s topic=%s depth=%s", path.slug, slug, depth)
    return progress_of(_with_completed(loaded, slug, done - {depth.number}))


def choose_branch(
    session: Session, account_id: int, path: Path, fork: str, chosen: str
) -> Progress | Refusal:
    """Choose (or change) the branch at a fork; completions are never deleted."""
    loaded = load(session, account_id, path)
    node = loaded.graph.node(fork)
    if node is None or node.kind != "fork":
        return Refusal.topic_not_found
    if chosen not in loaded.visible.successors()[fork]:
        return Refusal.invalid_choice
    if unlocking.node_states(loaded.graph, loaded.learner)[fork] == "locked":
        return Refusal.fork_locked
    now = clock.now()
    session.execute(
        insert(ForkChoice)
        .values(
            account_id=account_id,
            fork_topic_id=loaded.topic_ids[fork],
            chosen_topic_id=loaded.topic_ids[chosen],
            updated_at=now,
        )
        .on_conflict_do_update(
            index_elements=["account_id", "fork_topic_id"],
            set_={"chosen_topic_id": loaded.topic_ids[chosen], "updated_at": now},
        )
    )
    logger.info("my_roadmap.fork_chosen path=%s fork=%s chosen=%s", path.slug, fork, chosen)
    choices = {**loaded.learner.choices, fork: chosen}
    return progress_of(replace(loaded, learner=replace(loaded.learner, choices=choices)))
