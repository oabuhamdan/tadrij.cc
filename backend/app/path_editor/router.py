"""Owner API of the path editor (O03): the picker, the overview and publish."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response
from fastapi import Path as UrlPath

from app.auth.policies import CurrentAccount
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import MAX_OFFSET, Page
from app.path_editor import links_service, overview_service, picker_service, topics_service
from app.path_editor.links_schemas import PathLinksBody, PathLinksOut
from app.path_editor.policy import EditablePathDep, require_owner
from app.path_editor.schemas import EditorNode, EditorOverview, EditorOwnedPath, PublishResult
from app.path_editor.topics_schemas import CreateTopicBody, EditorNodesOut, UpdateTopicBody

router = APIRouter(tags=["path-editor"])

OwnerDep = Annotated[CurrentAccount, Depends(require_owner)]
MAX_PICKER_LIMIT = 50
TopicSlug = Annotated[str, UrlPath(max_length=64)]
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
