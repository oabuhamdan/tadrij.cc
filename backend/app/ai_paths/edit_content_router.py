"""Routes a model calls to edit topics, levels and resources (spec feature 7, ADR 0018).

Each route is the path editor's route for the same operation, under `/api/ai/paths/{slug}`, with
the editor's body and answer; the token's scope, the reach and the audit are in the service.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Response

from app.ai_paths import audit, scopes
from app.ai_paths import edit_content_service as service
from app.ai_paths.auth import AiCallerDep
from app.ai_paths.edit_content_schemas import AiPositionBody, Depth, PathSlug, ResourceId, TopicSlug
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.path_editor.levels_schemas import LevelBody, LevelEdit, ResourceBody, ResourceEdit
from app.path_editor.schemas import EditorNode
from app.path_editor.topics_schemas import CreateTopicBody, EditorNodesOut, UpdateTopicBody

SlugParam = Annotated[PathSlug, Path()]
TopicParam = Annotated[TopicSlug, Path()]
DepthParam = Annotated[Depth, Path()]
ResourceParam = Annotated[ResourceId, Path()]

CONTENT_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"model": ApiErrorBody, "description": "invalid_token"},
    403: {"model": ApiErrorBody, "description": "ai_paths_disabled, insufficient_scope"},
    404: {
        "model": ApiErrorBody,
        "description": "path_not_found (unknown or out of reach), topic_not_found, "
        "level_not_found, resource_not_found",
    },
    409: {
        "model": ApiErrorBody,
        "description": "level_order, level_not_offered, too_many_resources, topic_has_followers, "
        "topic_has_progress, topic_has_contributions, level_has_progress, "
        "level_has_contributions",
    },
    422: {
        "model": ApiErrorBody,
        "description": "validation_error, needs_parent, parent_must_be_topic, step_full, "
        "would_cycle, too_many_topics, no_levels, from_depth_topics_only, invalid_url, "
        "url_not_allowed, both_languages",
    },
    429: {"model": ApiErrorBody, "description": "rate_limited"},
}
BASE = "/ai/paths/{slug}/topics"
LEVEL = BASE + "/{topic}/levels/{depth}"


def _guard(tool: audit.Tool) -> Any:
    return Depends(scopes.require_scope(tool))


def add_content_routes(router: APIRouter) -> None:
    """Declare the nine content routes on the feature `router` (every route is declared
    directly on it, so the access-policy check in `core.access` sees each one)."""

    @router.post(
        BASE, status_code=201, dependencies=[_guard("create_topic")], responses=CONTENT_ERRORS
    )
    def create_topic(
        slug: SlugParam, body: CreateTopicBody, caller: AiCallerDep, session: SessionDep
    ) -> EditorNode:
        """Add a topic, fork or milestone after `comes_after` (a topic slug); within the reach."""
        return service.create_topic(session, caller, slug, body)

    @router.patch(
        BASE + "/{topic}", dependencies=[_guard("update_topic")], responses=CONTENT_ERRORS
    )
    def update_topic(
        slug: SlugParam,
        topic: TopicParam,
        body: UpdateTopicBody,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> EditorNodesOut:
        """Rename, move (`comes_after`) or set `from_depth`; returns every node of the path."""
        return service.update_topic(session, caller, slug, topic, body)

    @router.delete(
        BASE + "/{topic}",
        status_code=204,
        dependencies=[_guard("delete_topic")],
        responses=CONTENT_ERRORS,
    )
    def delete_topic(
        slug: SlugParam, topic: TopicParam, caller: AiCallerDep, session: SessionDep
    ) -> Response:
        """Delete a topic nobody follows, with its levels and resources (destructive)."""
        service.delete_topic(session, caller, slug, topic)
        return Response(status_code=204)

    @router.put(LEVEL, dependencies=[_guard("put_level")], responses=CONTENT_ERRORS)
    def put_level(
        slug: SlugParam,
        topic: TopicParam,
        depth: DepthParam,
        body: LevelBody,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> LevelEdit:
        """Offer a level or replace its summary, hours and whole checklist."""
        return service.put_level(session, caller, slug, topic, depth, body)

    @router.delete(
        LEVEL, status_code=204, dependencies=[_guard("delete_level")], responses=CONTENT_ERRORS
    )
    def delete_level(
        slug: SlugParam,
        topic: TopicParam,
        depth: DepthParam,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> Response:
        """Turn a level off with its checklist and resources (destructive)."""
        service.delete_level(session, caller, slug, topic, depth)
        return Response(status_code=204)

    @router.put(
        BASE + "/{topic}/positions/{depth}",
        dependencies=[_guard("put_position")],
        responses=CONTENT_ERRORS,
    )
    def put_position(
        slug: SlugParam,
        topic: TopicParam,
        depth: DepthParam,
        body: AiPositionBody,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> EditorNode:
        """Draw a topic at (x, y) at one depth, or clear that depth with both null."""
        return service.put_position(session, caller, slug, topic, depth, body)

    @router.post(
        LEVEL + "/resources",
        status_code=201,
        dependencies=[_guard("create_resource")],
        responses=CONTENT_ERRORS,
    )
    def create_resource(
        slug: SlugParam,
        topic: TopicParam,
        depth: DepthParam,
        body: ResourceBody,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> ResourceEdit:
        """Append a resource to an offered level."""
        return service.create_resource(session, caller, slug, topic, depth, body)

    @router.put(
        LEVEL + "/resources/{resource_id}",
        dependencies=[_guard("replace_resource")],
        responses=CONTENT_ERRORS,
    )
    def replace_resource(
        slug: SlugParam,
        topic: TopicParam,
        depth: DepthParam,
        resource_id: ResourceParam,
        body: ResourceBody,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> ResourceEdit:
        """Replace every field, step and link of a resource; its id and place stay."""
        return service.replace_resource(session, caller, slug, topic, depth, resource_id, body)

    @router.delete(
        LEVEL + "/resources/{resource_id}",
        status_code=204,
        dependencies=[_guard("delete_resource")],
        responses=CONTENT_ERRORS,
    )
    def delete_resource(
        slug: SlugParam,
        topic: TopicParam,
        depth: DepthParam,
        resource_id: ResourceParam,
        caller: AiCallerDep,
        session: SessionDep,
    ) -> Response:
        """Remove a resource; the later ones move up (destructive)."""
        service.delete_resource(session, caller, slug, topic, depth, resource_id)
        return Response(status_code=204)
