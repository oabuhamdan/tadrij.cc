"""Levels of topics: how many each topic has, and a topic's levels with every child list."""

from collections import defaultdict
from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.roadmap_map.models import (
    LevelChecklistItem,
    LevelOutcome,
    Resource,
    ResourceLink,
    ResourceStep,
    TopicLevel,
)


def level_counts(session: Session, topic_ids: list[int]) -> dict[int, int]:
    """Levels per topic id in one query; a topic with none (fork, milestone) is absent."""
    rows = session.execute(
        select(TopicLevel.topic_id, func.count())
        .where(TopicLevel.topic_id.in_(topic_ids))
        .group_by(TopicLevel.topic_id)
    )
    return {topic_id: count for topic_id, count in rows}


def _texts(rows: Iterable[tuple[int, str, str]]) -> dict[int, list[Localized]]:
    """Group (parent id, ar, en) rows, already ordered by position, by parent id."""
    grouped: dict[int, list[Localized]] = defaultdict(list)
    for parent_id, ar, en in rows:
        grouped[parent_id].append(Localized(ar=ar, en=en))
    return grouped


def level_outcomes(session: Session, level_ids: list[int]) -> dict[int, list[Localized]]:
    """Outcomes per level id, in position order, from one query."""
    return _texts(
        session.execute(
            select(LevelOutcome.level_id, LevelOutcome.text_ar, LevelOutcome.text_en)
            .where(LevelOutcome.level_id.in_(level_ids))
            .order_by(LevelOutcome.level_id, LevelOutcome.position)
        )
    )


def level_checklists(session: Session, level_ids: list[int]) -> dict[int, list[Localized]]:
    """Checklist items per level id, in position order, from one query."""
    return _texts(
        session.execute(
            select(
                LevelChecklistItem.level_id,
                LevelChecklistItem.text_ar,
                LevelChecklistItem.text_en,
            )
            .where(LevelChecklistItem.level_id.in_(level_ids))
            .order_by(LevelChecklistItem.level_id, LevelChecklistItem.position)
        )
    )


def resource_steps(session: Session, resource_ids: list[int]) -> dict[int, list[Localized]]:
    """Steps per resource id, in position order, from one query."""
    return _texts(
        session.execute(
            select(ResourceStep.resource_id, ResourceStep.text_ar, ResourceStep.text_en)
            .where(ResourceStep.resource_id.in_(resource_ids))
            .order_by(ResourceStep.resource_id, ResourceStep.position)
        )
    )


def topic_levels(session: Session, topic_id: int) -> list[TopicLevel]:
    """The topic's levels in depth order."""
    return list(
        session.scalars(
            select(TopicLevel).where(TopicLevel.topic_id == topic_id).order_by(TopicLevel.depth)
        )
    )


def level_resources(session: Session, level_ids: list[int]) -> list[Resource]:
    """Every resource of the levels, ordered by level then position, from one query."""
    return list(
        session.scalars(
            select(Resource)
            .where(Resource.level_id.in_(level_ids))
            .order_by(Resource.level_id, Resource.position)
        )
    )


def resource_links(session: Session, resource_ids: list[int]) -> list[ResourceLink]:
    """Every extra link of the resources, ordered by resource then position."""
    return list(
        session.scalars(
            select(ResourceLink)
            .where(ResourceLink.resource_id.in_(resource_ids))
            .order_by(ResourceLink.resource_id, ResourceLink.position)
        )
    )
