"""The students of a path and the path they walk, loaded in a fixed number of queries.

A student of a path is an account with a saved target on it or a completed level on one of its
topics (CONTEXT.md "Student of a path"). Every number of the owner screens is computed from
this one `Cohort`.
"""

from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select, union
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core.i18n import Localized
from app.my_roadmap import unlocking
from app.my_roadmap.models import ForkChoice, LevelCompletion
from app.onboarding.models import PathTarget
from app.roadmap_map.models import TopicLevel, TopicLink
from app.roadmaps.models import Topic


@dataclass(frozen=True)
class Stop:
    """A node of the path: its titles, kind and the depths its owner has written."""

    slug: str
    title: Localized
    kind: str
    offered: frozenset[int]


@dataclass(frozen=True)
class Student:
    """One student's facts on the path: `completed` maps topic slug to depth to finish instant."""

    id: int
    name: str
    joined_at: datetime
    target: int | None
    completed: dict[str, dict[int, datetime]]
    choices: dict[str, str]


@dataclass(frozen=True)
class Cohort:
    """The path graph, its stops in route order and every student, as of `now`."""

    path_id: int
    now: datetime
    zone: ZoneInfo
    graph: unlocking.PathGraph
    stops: dict[str, Stop]
    students: tuple[Student, ...]

    @property
    def today(self) -> date:
        """The current Amman calendar day."""
        return self.day_of(self.now)

    def day_of(self, instant: datetime) -> date:
        """The calendar day of an instant in the platform zone."""
        return instant.astimezone(self.zone).date()


def load_cohort(session: Session, path_id: int, now: datetime, zone: ZoneInfo) -> Cohort:
    """Read the path graph and its students' facts in seven queries, whatever their number."""
    topics = session.execute(
        select(Topic.id, Topic.slug, Topic.kind, Topic.title_ar, Topic.title_en, Topic.from_depth)
        .where(Topic.path_id == path_id)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    slug_of = {row.id: row.slug for row in topics}
    offered: dict[int, set[int]] = {}
    for topic_id, depth in session.execute(
        select(TopicLevel.topic_id, TopicLevel.depth)
        .join(Topic, Topic.id == TopicLevel.topic_id)
        .where(Topic.path_id == path_id)
    ):
        offered.setdefault(topic_id, set()).add(depth)
    after: dict[str, list[str]] = {row.slug: [] for row in topics}
    for topic_id, after_id in session.execute(
        select(TopicLink.topic_id, TopicLink.after_topic_id)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .where(Topic.path_id == path_id)
    ):
        after[slug_of[topic_id]].append(slug_of[after_id])
    graph = unlocking.PathGraph(
        tuple(
            unlocking.GraphNode(
                row.slug,
                row.kind,
                len(offered.get(row.id, ())),
                tuple(after[row.slug]),
                row.from_depth,
            )
            for row in topics
        )
    )
    stops = {
        row.slug: Stop(
            row.slug,
            Localized(ar=row.title_ar, en=row.title_en),
            row.kind,
            frozenset(offered.get(row.id, ())),
        )
        for row in topics
    }
    return Cohort(path_id, now, zone, graph, stops, _students(session, path_id, slug_of))


def _students(session: Session, path_id: int, slug_of: dict[int, str]) -> tuple[Student, ...]:
    """The students with their targets, completions and fork choices (four queries)."""
    ids = union(
        select(PathTarget.account_id).where(PathTarget.path_id == path_id),
        select(LevelCompletion.account_id)
        .join(Topic, Topic.id == LevelCompletion.topic_id)
        .where(Topic.path_id == path_id),
    ).subquery()
    accounts = session.execute(
        select(Account.id, Account.display_name, Account.created_at)
        .where(Account.id.in_(select(ids.c.account_id)))
        .order_by(Account.id)
    ).all()
    targets = dict(
        session.execute(
            select(PathTarget.account_id, PathTarget.depth).where(PathTarget.path_id == path_id)
        ).all()
    )
    completed: dict[int, dict[str, dict[int, datetime]]] = {}
    for account_id, topic_id, depth, at in session.execute(
        select(
            LevelCompletion.account_id,
            LevelCompletion.topic_id,
            LevelCompletion.depth,
            LevelCompletion.completed_at,
        )
        .join(Topic, Topic.id == LevelCompletion.topic_id)
        .where(Topic.path_id == path_id)
    ):
        completed.setdefault(account_id, {}).setdefault(slug_of[topic_id], {})[depth] = at
    choices: dict[int, dict[str, str]] = {}
    for account_id, fork_id, chosen_id in session.execute(
        select(ForkChoice.account_id, ForkChoice.fork_topic_id, ForkChoice.chosen_topic_id)
        .join(Topic, Topic.id == ForkChoice.fork_topic_id)
        .where(Topic.path_id == path_id)
    ):
        choices.setdefault(account_id, {})[slug_of[fork_id]] = slug_of[chosen_id]
    return tuple(
        Student(
            row.id,
            row.display_name,
            row.created_at,
            targets.get(row.id),
            completed.get(row.id, {}),
            choices.get(row.id, {}),
        )
        for row in accounts
    )
