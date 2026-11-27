"""Readiness of a path: how many of its resources are complete (spec "Decisions").

A resource is complete when at least `COMPLETE_AT` of its five details are filled: about,
a step, done-when, a link (the main url or an extra link) and notes. A bilingual field counts
as filled only when both languages are. This module is the one place that defines it.
"""

from dataclasses import dataclass

from sqlalchemy import ColumnElement, Integer, case, exists, func, select
from sqlalchemy.orm import Session

from app.roadmap_map.models import Resource, ResourceLink, ResourceStep, TopicLevel
from app.roadmaps.models import Topic

DETAILS = 5
COMPLETE_AT = 4
LEVELS_PER_TOPIC = 3


@dataclass(frozen=True)
class Readiness:
    """The header numbers of the editor over a path's topics (forks and milestones excluded)."""

    topics: int
    resources: int
    unavailable_levels: int
    resources_missing_details: int
    percent: int


def _flag(condition: ColumnElement[bool]) -> ColumnElement[int]:
    return case((condition, 1), else_=0)


def resource_detail_count() -> ColumnElement[int]:
    """SQL expression: how many of a resource's five details are filled (0..5)."""
    has_step = exists().where(ResourceStep.resource_id == Resource.id)
    has_link = exists().where(ResourceLink.resource_id == Resource.id)
    return (
        _flag(Resource.about_ar.is_not(None) & Resource.about_en.is_not(None))
        + _flag(has_step)
        + _flag(Resource.done_when_ar.is_not(None) & Resource.done_when_en.is_not(None))
        + _flag(Resource.url.is_not(None) | has_link)
        + _flag(Resource.tip_ar.is_not(None) & Resource.tip_en.is_not(None))
    )


def percent_of(complete: int, total: int) -> int:
    """`100 x complete / total` rounded half up; 0 when there is nothing."""
    if total == 0:
        return 0
    return (200 * complete + total) // (2 * total)


def readiness(session: Session, path_id: int) -> Readiness:
    """Count topics, resources and gaps of the path in three queries, whatever its size."""
    topic_filter = (Topic.path_id == path_id, Topic.kind == "topic")
    topics = session.scalar(select(func.count()).select_from(Topic).where(*topic_filter)) or 0
    levels = (
        session.scalar(
            select(func.count())
            .select_from(TopicLevel)
            .join(Topic, TopicLevel.topic_id == Topic.id)
            .where(*topic_filter)
        )
        or 0
    )
    resources, complete = session.execute(
        select(
            func.count(),
            func.coalesce(func.sum(_flag(resource_detail_count() >= COMPLETE_AT)), 0).cast(Integer),
        )
        .select_from(Resource)
        .join(TopicLevel, Resource.level_id == TopicLevel.id)
        .join(Topic, TopicLevel.topic_id == Topic.id)
        .where(*topic_filter)
    ).one()
    return Readiness(
        topics=topics,
        resources=resources,
        unavailable_levels=LEVELS_PER_TOPIC * topics - levels,
        resources_missing_details=resources - complete,
        percent=percent_of(complete, resources),
    )
