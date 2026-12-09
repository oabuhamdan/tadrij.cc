"""The read tools of a model (spec feature 4 `ai-read`): owners, paths and one whole path.

Everything is within the token's reach (`scopes.restrict_to_reach`, `scopes.reach`): an AI-created
path unless the token holds `paths:all`. Rules are the editor's and the admin page's own
(`admin_paths.service`, `go_live`, `levels_service`), so what a model reads equals what an admin
sees. Each read is a fixed number of statements however many rows or topics, and is audited
`listed` with the path id when there is one.
"""

from urllib.parse import quote

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, aliased

from app.admin_paths import counts, go_live
from app.admin_paths import service as admin_paths
from app.admin_paths.schemas import AdminPathTrainerOption
from app.ai_paths import audit, scopes
from app.ai_paths.auth import AiCaller
from app.ai_paths.models import AiCreatedPathRecord
from app.ai_paths.read_schemas import (
    AiGoLive,
    AiOwnerRow,
    AiPathDetail,
    AiPathHeader,
    AiPathRow,
    AiTopicRead,
    ReadStatus,
)
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.fields.models import Field
from app.fields.service import field_ref
from app.path_editor import levels_service, links_service
from app.roadmap_map.depth_positions import depth_positions
from app.roadmap_map.models import PathProfile, TopicLink, TopicProfile
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

EDITOR_ROUTE = "/owner/editor"  # frontend/src/features/path-editor/routes.tsx


def _owner_row(option: AdminPathTrainerOption | None) -> AiOwnerRow | None:
    """The owner as slug and name; `has_account` stays inside the admin screens."""
    return None if option is None else AiOwnerRow(slug=option.slug, name=option.name)


def list_owners(session: Session, caller: AiCaller, page: PageParams) -> Page[AiOwnerRow]:
    """Trainer profiles in the admin owner-options order, as `{slug, name}`."""
    options = admin_paths.list_owner_options(session, page)
    audit.record_call(session, caller.token_id, "list_owners", "listed")
    return Page[AiOwnerRow](
        items=[AiOwnerRow(slug=o.slug, name=o.name) for o in options.items],
        total=options.total,
        limit=page.limit,
        offset=page.offset,
    )


def list_paths(
    session: Session, caller: AiCaller, page: PageParams, status: ReadStatus | None
) -> Page[AiPathRow]:
    """Paths in reach in catalogue order (`display_order`, `slug`), optionally of one status:
    three statements (page, total, topic counts)."""
    scoped = scopes.restrict_to_reach(select(Path), caller)
    if status is not None:
        scoped = scoped.where(Path.status == status)
    owner = aliased(Trainer)
    created = exists().where(AiCreatedPathRecord.path_id == Path.id).label("created_by_ai")
    rows = session.execute(
        scoped.add_columns(PathProfile.last_reviewed_on, owner.listed, created, Field)
        .join(Field, Field.id == Path.field_id)
        .outerjoin(PathProfile, PathProfile.path_id == Path.id)
        .outerjoin(owner, owner.id == Path.owner_id)
        .order_by(Path.display_order, Path.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(scoped.subquery())) or 0
    topic_counts = counts.topic_counts(session, [path.id for path, *_ in rows])
    items = []
    for path, reviewed, owner_listed, created_by_ai, field in rows:
        topics = topic_counts.get(path.id, 0)
        state = go_live.go_live(path, topics, owner_listed, reviewed)
        items.append(
            AiPathRow(
                slug=path.slug,
                title=Localized(ar=path.title_ar, en=path.title_en),
                status=path.status,
                field=field_ref(field),
                created_by_ai=created_by_ai,
                topics=topics,
                go_live=AiGoLive(ready=state.ready, missing=state.missing),
            )
        )
    audit.record_call(session, caller.token_id, "list_paths", "listed")
    return Page[AiPathRow](items=items, total=total, limit=page.limit, offset=page.offset)


def path_header(session: Session, path_id: int) -> AiPathHeader:
    """The path-level fields of path `path_id` as a model sees them (no `has_account`)."""
    row = admin_paths.get_row(session, path_id)
    summary_ar, summary_en = session.execute(
        select(Path.summary_ar, Path.summary_en).where(Path.id == path_id)
    ).one()
    return AiPathHeader(
        slug=row.slug,
        title=row.title,
        summary=Localized(ar=summary_ar, en=summary_en),
        status=row.status,
        field=row.field,
        audience=row.audience,
        hours=row.hours,
        cover_url=row.cover_url,
        owner=_owner_row(row.owner),
        backup_owner=_owner_row(row.backup_owner),
        last_reviewed_on=row.last_reviewed_on,
        go_live=row.go_live,
    )


def get_path(session: Session, caller: AiCaller, slug: str, public_base_url: str) -> AiPathDetail:
    """The whole path `slug` with its topics, levels, resources and links, in a fixed number of
    statements. 404 `path_not_found` outside the token's reach."""
    path_id = scopes.reach(session, caller, slug)
    header = path_header(session, path_id)
    created = session.scalar(select(exists().where(AiCreatedPathRecord.path_id == path_id)))
    detail = AiPathDetail(
        **header.model_dump(),
        created_by_ai=bool(created),
        links=links_service.read_links(session, path_id),
        topics=_topics(session, path_id),
        editor_url=f"{public_base_url.rstrip('/')}{EDITOR_ROUTE}?path={quote(header.slug)}",
    )
    audit.record_call(session, caller.token_id, "get_path", "listed", path_id)
    return detail


def _topics(session: Session, path_id: int) -> list[AiTopicRead]:
    """Every node of the path in route order (step, position); five statements plus the levels'
    own batch (the fifth reads every depth position at once). `comes_after` is the parents'
    slugs, as the write tools take them."""
    rows = session.execute(
        select(Topic, TopicProfile.map_x, TopicProfile.map_y)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id == path_id)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    topics = [topic for topic, _, _ in rows]
    parent = aliased(Topic)
    parents: dict[int, list[str]] = {}
    for topic_id, parent_slug in session.execute(
        select(TopicLink.topic_id, parent.slug)
        .join(parent, parent.id == TopicLink.after_topic_id)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .where(Topic.path_id == path_id)
        .order_by(parent.step, parent.step_position)
    ):
        parents.setdefault(topic_id, []).append(parent_slug)
    levels = levels_service.read_levels_of(
        session, [topic.id for topic in topics if topic.kind == "topic"]
    )
    overrides = depth_positions(session, [topic.id for topic in topics])
    return [
        AiTopicRead(
            slug=topic.slug,
            kind=topic.kind,
            title=Localized(ar=topic.title_ar, en=topic.title_en),
            comes_after=parents.get(topic.id, []),
            from_depth=topic.from_depth,
            map_x=map_x,
            map_y=map_y,
            levels=levels.get(topic.id, []),
            positions=overrides.get(topic.id, []),
        )
        for topic, map_x, map_y in rows
    ]
