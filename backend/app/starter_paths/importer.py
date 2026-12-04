"""Write the starter paths into the database (idempotent; safe in production).

Reuses the sample seeds' own upsert helpers, so a starter path is stored exactly like any other
path. Fields and the owner trainer are created only when missing and never overwritten; a
starter path itself is reset to the shipped content on every run.
"""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import clock
from app.fields.models import Field
from app.roadmap_map.level_samples import LevelSample
from app.roadmap_map.level_seed import _upsert_level
from app.roadmap_map.models import TopicLevel
from app.roadmap_map.seed import Node, _sync_links, _sync_trails, _upsert_nodes, _upsert_profile
from app.roadmaps.models import Path
from app.roadmaps.seed import SamplePath, SampleTopic, _apply, _upsert_topic
from app.starter_paths.data_engineering import PATH as DATA_ENGINEERING
from app.starter_paths.definitions import StarterPath
from app.starter_paths.seo_mastery import PATH as SEO_MASTERY
from app.trainers.models import Trainer

STARTER_PATHS = (DATA_ENGINEERING, SEO_MASTERY)
OWNER_SLUG = "editorial-team"

# Fields a starter path may sit in: slug -> (Arabic, English, display order).
FIELDS = {
    "data": ("البيانات", "Data", 2),
    "marketing": ("التسويق الرقمي", "Digital marketing", 4),
}


def import_starter_paths(session: Session) -> list[str]:
    """Create or reset every starter path; returns their slugs."""
    now = clock.now()
    for slug, (name_ar, name_en, order) in FIELDS.items():
        _ensure_field(session, slug, name_ar, name_en, order)
    _ensure_owner(session, STARTER_PATHS[0].field_slug)
    session.flush()
    for starter in STARTER_PATHS:
        path = session.scalar(select(Path).where(Path.slug == starter.slug))
        if path is None:
            path = Path(slug=starter.slug, created_at=now, updated_at=now)
        _apply(session, path, _sample_path(starter))
        session.add(path)
        session.flush()
        _write_topics(session, path, starter)
    return [starter.slug for starter in STARTER_PATHS]


def _ensure_field(session: Session, slug: str, name_ar: str, name_en: str, order: int) -> None:
    """Add the field when no field has this slug."""
    if session.scalar(select(Field.id).where(Field.slug == slug)) is not None:
        return
    now = clock.now()
    session.add(
        Field(
            slug=slug,
            name_ar=name_ar,
            name_en=name_en,
            display_order=order,
            created_at=now,
            updated_at=now,
        )
    )


def _ensure_owner(session: Session, field_slug: str) -> None:
    """Add the editorial team as the owner profile when it does not exist yet."""
    if session.scalar(select(Trainer.id).where(Trainer.slug == OWNER_SLUG)) is not None:
        return
    field_id = session.scalars(select(Field.id).where(Field.slug == field_slug)).one()
    session.add(
        Trainer(
            slug=OWNER_SLUG,
            name_ar="فريق التحرير",
            name_en="Editorial team",
            role_ar="يجمع أفضل المصادر المجانية على الإنترنت",
            role_en="Curates the best free resources on the web",
            field_id=field_id,
            display_order=99,
            created_at=clock.now(),
        )
    )


def _sample_path(starter: StarterPath) -> SamplePath:
    """The stored path values, in the shape the sample seed's `_apply` takes."""
    return SamplePath(
        starter.slug,
        starter.title[0],
        starter.title[1],
        starter.summary[0],
        starter.summary[1],
        "live",
        starter.audience,
        None,
        starter.field_slug,
        OWNER_SLUG,
        starter.hours,
        starter.display_order,
    )


def _write_topics(session: Session, path: Path, starter: StarterPath) -> None:
    """Topics in route order (one per step), their map, trail and levels."""
    nodes: list[Node] = []
    for step, topic in enumerate(starter.topics, start=1):
        _upsert_topic(
            session,
            path.id,
            SampleTopic(
                topic.slug,
                topic.title[0],
                topic.title[1],
                topic.short_title[0],
                topic.short_title[1],
                step,
                1,
            ),
        )
        after = (starter.topics[step - 2].slug,) if step > 1 else ()
        nodes.append(Node(topic.slug, topic.x, topic.y, topic.description, after))
    session.flush()
    _upsert_profile(session, path.id, starter.reviewed_on)
    _sync_links(session, path.id, ())
    ids = _upsert_nodes(session, path.id, tuple(nodes))
    _sync_trails(session, ids, tuple(nodes))
    for topic in starter.topics:
        _write_levels(session, ids[topic.slug], topic.levels)


def _write_levels(session: Session, topic_id: int, levels: tuple[LevelSample, ...]) -> None:
    """Upsert the topic's levels and drop any deeper one left from an earlier version."""
    for depth, sample in enumerate(levels, start=1):
        _upsert_level(session, topic_id, depth, sample)
    session.execute(
        delete(TopicLevel).where(TopicLevel.topic_id == topic_id, TopicLevel.depth > len(levels))
    )
