"""Owner API of the path editor (O03): the picker, the overview and publish."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response
from fastapi import Path as UrlPath

from app.auth.policies import CurrentAccount
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import MAX_OFFSET, Page
from app.path_editor import (
    depth_service,
    levels_service,
    links_service,
    overview_service,
    picker_service,
    resources_service,
    topics_service,
)
from app.path_editor.levels_schemas import (
    LevelBody,
    LevelEdit,
    ResourceBody,
    ResourceEdit,
    TopicEditorOut,
)
from app.path_editor.links_schemas import PathLinksBody, PathLinksOut
from app.path_editor.policy import EditablePathDep, require_owner
from app.path_editor.schemas import EditorNode, EditorOverview, EditorOwnedPath, PublishResult
from app.path_editor.topics_schemas import (
    CreateTopicBody,
    EditorNodesOut,
    PositionBody,
    UpdateTopicBody,
)

router = APIRouter(tags=["path-editor"])

OwnerDep = Annotated[CurrentAccount, Depends(require_owner)]
MAX_PICKER_LIMIT = 50
TopicSlug = Annotated[str, UrlPath(max_length=64)]
Depth = Annotated[int, UrlPath(ge=1, le=3)]
ResourceId = Annotated[int, UrlPath(ge=1, le=2**31 - 1)]
NOT_ALLOWED: dict[int | str, dict[str, Any]] = {
    403: {"model": ApiErrorBody, "description": "forbidden"},
    404: {"model": ApiErrorBody, "description": "path_not_found (admin only)"},
}


@router.get("/owner/paths", responses={403: NOT_ALLOWED[403]})
def list_owned_paths(
    session: SessionDep,
    owner: OwnerDep,
    limit: Annotated[int, Query(ge=1, le=MAX_PICKER_LIMIT)] = MAX_PICKER_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> Page[EditorOwnedPath]:
    """The paths the signed-in account owns, for the editor's path picker."""
    return picker_service.owned_paths_page(session, owner.id, limit, offset)


@router.get("/owner/paths/{slug}/editor", responses=NOT_ALLOWED)
def get_editor(session: SessionDep, path: EditablePathDep) -> EditorOverview:
    """Header numbers, stats, links and nodes of the path being edited."""
    return overview_service.get_overview(session, path.id)


@router.post(
    "/owner/paths/{slug}/publish",
    responses={**NOT_ALLOWED, 409: {"model": ApiErrorBody, "description": "path_not_live"}},
)
def publish_path(session: SessionDep, path: EditablePathDep) -> PublishResult:
    """Stamp the publish instant and today's review date (ADR 0008); idempotent."""
    return overview_service.publish(session, path.id)


@router.put("/owner/paths/{slug}/links", responses={**NOT_ALLOWED})
def put_links(session: SessionDep, path: EditablePathDep, body: PathLinksBody) -> PathLinksOut:
    """Replace the path's links with the list sent; the list order is the button order."""
    return PathLinksOut(links=links_service.replace_links(session, path.id, body.links))


@router.post("/owner/paths/{slug}/topics", status_code=201, responses=NOT_ALLOWED)
def create_topic(session: SessionDep, path: EditablePathDep, body: CreateTopicBody) -> EditorNode:
    """Add a topic, fork or milestone after its parent; existing nodes never move."""
    return topics_service.create_topic(session, path.id, body)


@router.patch("/owner/paths/{slug}/topics/{topic_slug}", responses=NOT_ALLOWED)
def update_topic(
    session: SessionDep, path: EditablePathDep, topic_slug: TopicSlug, body: UpdateTopicBody
) -> EditorNodesOut:
    """Rename a node or replace what it comes after; returns every node (steps may change)."""
    return EditorNodesOut(topics=topics_service.rename_or_move(session, path.id, topic_slug, body))


@router.put("/owner/paths/{slug}/topics/{topic_slug}/positions/{depth}", responses=NOT_ALLOWED)
def put_position(
    session: SessionDep,
    path: EditablePathDep,
    topic_slug: TopicSlug,
    depth: Depth,
    body: PositionBody,
) -> EditorNode:
    """Draw a node at (x, y) at one depth, leaving the other depths on the base position."""
    return depth_service.put_position(session, path.id, topic_slug, depth, body.map_x, body.map_y)


@router.delete("/owner/paths/{slug}/topics/{topic_slug}/positions/{depth}", responses=NOT_ALLOWED)
def reset_position(
    session: SessionDep, path: EditablePathDep, topic_slug: TopicSlug, depth: Depth
) -> EditorNode:
    """Reset a node to its base position at one depth (idempotent)."""
    return depth_service.reset_position(session, path.id, topic_slug, depth)


@router.delete(
    "/owner/paths/{slug}/topics/{topic_slug}",
    status_code=204,
    responses={
        **NOT_ALLOWED,
        409: {
            "model": ApiErrorBody,
            "description": "topic_has_followers, topic_has_progress or topic_has_contributions",
        },
    },
)
def delete_topic(session: SessionDep, path: EditablePathDep, topic_slug: TopicSlug) -> Response:
    """Remove a node that nothing comes after; its levels and resources go with it."""
    topics_service.delete_topic(session, path.id, topic_slug)
    return Response(status_code=204)


LEVEL_CONFLICTS: dict[int | str, dict[str, Any]] = {
    **NOT_ALLOWED,
    409: {
        "model": ApiErrorBody,
        "description": "level_order, level_has_progress, level_has_contributions",
    },
}
RESOURCE_ERRORS: dict[int | str, dict[str, Any]] = {
    **NOT_ALLOWED,
    409: {"model": ApiErrorBody, "description": "level_not_offered, too_many_resources"},
}


@router.get("/owner/paths/{slug}/topics/{topic_slug}/editor", responses=NOT_ALLOWED)
def get_topic_editor(
    session: SessionDep, path: EditablePathDep, topic_slug: TopicSlug
) -> TopicEditorOut:
    """A topic with its three levels, checklists and resources for the level editor."""
    return levels_service.topic_editor(session, path.id, topic_slug)


@router.put("/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}", responses=LEVEL_CONFLICTS)
def put_level(
    session: SessionDep, path: EditablePathDep, topic_slug: TopicSlug, depth: Depth, body: LevelBody
) -> LevelEdit:
    """Offer a level or update its summary, hours and checklist; outcomes stay."""
    return levels_service.put_level(session, path.id, topic_slug, depth, body)


@router.delete(
    "/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}",
    status_code=204,
    responses=LEVEL_CONFLICTS,
)
def delete_level(
    session: SessionDep, path: EditablePathDep, topic_slug: TopicSlug, depth: Depth
) -> Response:
    """Turn a level off with its checklist, outcomes and resources (guarded like a topic)."""
    levels_service.delete_level(session, path.id, topic_slug, depth)
    return Response(status_code=204)


@router.post(
    "/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}/resources",
    status_code=201,
    responses=RESOURCE_ERRORS,
)
def create_resource(
    session: SessionDep,
    path: EditablePathDep,
    topic_slug: TopicSlug,
    depth: Depth,
    body: ResourceBody,
) -> ResourceEdit:
    """Append a resource to an offered level."""
    return resources_service.create_resource(session, path.id, topic_slug, depth, body)


@router.put(
    "/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}/resources/{resource_id}",
    responses=RESOURCE_ERRORS,
)
def replace_resource(
    session: SessionDep,
    path: EditablePathDep,
    topic_slug: TopicSlug,
    depth: Depth,
    resource_id: ResourceId,
    body: ResourceBody,
) -> ResourceEdit:
    """Replace a resource's fields, steps and links; id and position stay."""
    return resources_service.replace_resource(
        session, path.id, topic_slug, depth, resource_id, body
    )


@router.delete(
    "/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}/resources/{resource_id}",
    status_code=204,
    responses=NOT_ALLOWED,
)
def delete_resource(
    session: SessionDep,
    path: EditablePathDep,
    topic_slug: TopicSlug,
    depth: Depth,
    resource_id: ResourceId,
) -> Response:
    """Remove a resource; later ones move up to close the gap."""
    resources_service.delete_resource(session, path.id, topic_slug, depth, resource_id)
    return Response(status_code=204)
