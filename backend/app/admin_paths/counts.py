"""Students and topics per path, each in one grouped query (the owner screens' definitions)."""

from collections.abc import Sequence

from sqlalchemy import func, select, union
from sqlalchemy.orm import Session

from app.my_roadmap.models import LevelCompletion
from app.onboarding.models import PathTarget
from app.roadmaps.models import Topic


def student_counts(session: Session, path_ids: Sequence[int]) -> dict[int, int]:
    """Students of each path: accounts with a target on it or a completed level on its topics."""
    pairs = union(
        select(PathTarget.path_id, PathTarget.account_id).where(PathTarget.path_id.in_(path_ids)),
        select(Topic.path_id, LevelCompletion.account_id)
        .join(Topic, Topic.id == LevelCompletion.topic_id)
        .where(Topic.path_id.in_(path_ids)),
    ).subquery()
    rows = session.execute(select(pairs.c.path_id, func.count()).group_by(pairs.c.path_id))
    return {path_id: count for path_id, count in rows}


def topic_counts(session: Session, path_ids: Sequence[int]) -> dict[int, int]:
    """Topics of each path (forks and milestones are not topics)."""
    rows = session.execute(
        select(Topic.path_id, func.count())
        .where(Topic.path_id.in_(path_ids), Topic.kind == "topic")
        .group_by(Topic.path_id)
    )
    return {path_id: count for path_id, count in rows}
