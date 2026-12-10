"""Seed the levels, outcomes, checklists and resources of the sample topics; idempotent."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.fields import sample_hvac
from app.roadmap_map.level_samples import (
    DETAILED,
    LEVEL_COUNTS,
    LevelSample,
    ResourceSample,
    placeholder_levels,
)
from app.roadmap_map.models import (
    LevelChecklistItem,
    LevelOutcome,
    Resource,
    ResourceLink,
    ResourceStep,
    TopicLevel,
)
from app.roadmaps.models import Path, Topic


def seed_levels(session: Session) -> None:
    """Upsert each sample topic's levels on `(topic, depth)` and their children by position."""
    counts = LEVEL_COUNTS | {
        (sample_hvac.PATH_SLUG, slug): len(levels) for slug, levels in sample_hvac.LEVELS.items()
    }
    detailed = DETAILED | {
        (sample_hvac.PATH_SLUG, slug): levels for slug, levels in sample_hvac.LEVELS.items()
    }
    for (path_slug, topic_slug), count in counts.items():
        topic = session.scalars(
            select(Topic)
            .join(Path, Path.id == Topic.path_id)
            .where(Path.slug == path_slug, Topic.slug == topic_slug)
        ).one()
        levels = detailed.get((path_slug, topic_slug)) or placeholder_levels(
            topic_slug, (topic.title_ar, topic.title_en), count
        )
        for depth, sample in enumerate(levels, start=1):
            _upsert_level(session, topic.id, depth, sample)
        session.execute(
            delete(TopicLevel).where(
                TopicLevel.topic_id == topic.id, TopicLevel.depth > len(levels)
            )
        )


def _upsert_level(session: Session, topic_id: int, depth: int, sample: LevelSample) -> None:
    """Create or update one level and replace its outcomes, checklist and resources."""
    level = session.scalars(
        select(TopicLevel).where(TopicLevel.topic_id == topic_id, TopicLevel.depth == depth)
    ).one_or_none() or TopicLevel(topic_id=topic_id, depth=depth)
    level.summary_ar, level.summary_en = sample.summary
    level.hours = sample.hours
    session.add(level)
    session.flush()
    session.execute(delete(LevelOutcome).where(LevelOutcome.level_id == level.id))
    session.execute(delete(LevelChecklistItem).where(LevelChecklistItem.level_id == level.id))
    session.flush()
    for position, (ar, en) in enumerate(sample.outcomes, start=1):
        session.add(LevelOutcome(level_id=level.id, position=position, text_ar=ar, text_en=en))
    for position, (ar, en) in enumerate(sample.checklist, start=1):
        session.add(
            LevelChecklistItem(level_id=level.id, position=position, text_ar=ar, text_en=en)
        )
    wanted = len(sample.resources)
    session.execute(
        delete(Resource).where(Resource.level_id == level.id, Resource.position > wanted)
    )
    for position, resource in enumerate(sample.resources, start=1):
        _upsert_resource(session, level.id, position, resource)


def _upsert_resource(
    session: Session, level_id: int, position: int, sample: ResourceSample
) -> None:
    """Create or update one resource and replace its steps and links."""
    row = session.scalars(
        select(Resource).where(Resource.level_id == level_id, Resource.position == position)
    ).one_or_none() or Resource(level_id=level_id, position=position)
    row.kind, row.url, row.language = sample.kind, sample.url, sample.language
    row.title_ar, row.title_en = sample.title
    row.meta_ar, row.meta_en = sample.meta or (None, None)
    row.about_ar, row.about_en = sample.about or (None, None)
    row.done_when_ar, row.done_when_en = sample.done_when or (None, None)
    row.tip_ar, row.tip_en = sample.tip or (None, None)
    session.add(row)
    session.flush()
    session.execute(delete(ResourceStep).where(ResourceStep.resource_id == row.id))
    session.execute(delete(ResourceLink).where(ResourceLink.resource_id == row.id))
    session.flush()
    for number, (ar, en) in enumerate(sample.steps, start=1):
        session.add(ResourceStep(resource_id=row.id, position=number, text_ar=ar, text_en=en))
    for number, ((ar, en), url) in enumerate(sample.links, start=1):
        session.add(
            ResourceLink(resource_id=row.id, position=number, label_ar=ar, label_en=en, url=url)
        )
