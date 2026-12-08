"""Create a whole draft path for a model in one transaction (spec feature 3, ADR 0017).

The path, topics, levels and resources are written by the path editor's own services, so every
editor rule (limits, https and allowlisted urls, both-or-neither texts, step layout) applies.
A failure at any point rolls back to a savepoint, so no partial path stays, and is audited.
The new path is recorded in `ai_created_path` in the same transaction: its reach (ADR 0018).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin_paths import service as admin_paths
from app.admin_paths import update_service
from app.admin_paths.schemas import AdminPathCreateForm, AdminPathUpdateForm
from app.ai_paths import scopes
from app.ai_paths.auth import AiCaller
from app.ai_paths.create_schemas import (
    MAX_RESOURCES_PER_CALL,
    AiCreatedPath,
    AiCreatedTopic,
    AiPathCreateBody,
    AiPathCreated,
    AiTopicBody,
)
from app.ai_paths.models import AiCreatedPathRecord
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.path_editor import levels_service, links_service, resources_service, topics_service
from app.path_editor.topics_schemas import CreateTopicBody
from app.roadmaps.models import Path
from app.trainers.models import Trainer

EDITOR_ROUTE = "/owner/editor"  # frontend/src/features/path-editor/routes.tsx


def create_path(
    session: Session, caller: AiCaller, body: AiPathCreateBody, public_base_url: str
) -> AiPathCreated:
    """Create the draft, owned by the issuing admin's trainer profile, and audit the call.

    A refusal (any `ApiError` from the checks or the editor services) leaves nothing behind
    (no `ai_created_path` row either) and is audited as `rejected` before it is raised again.
    """
    path, created = scopes.audited_write(
        session,
        caller,
        "create_path",
        None,
        None,
        lambda: _write(session, caller, body),
        outcome="created",
        path_id_of=lambda written: written[0].id,
    )
    return AiPathCreated(
        path=AiCreatedPath(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            status=path.status,
        ),
        topics=created,
        editor_url=f"{public_base_url.rstrip('/')}{EDITOR_ROUTE}?path={quote(path.slug)}",
    )


def _write(
    session: Session, caller: AiCaller, body: AiPathCreateBody
) -> tuple[Path, list[AiCreatedTopic]]:
    """Check the call's structure, then write the path and every node of it."""
    check_structure(body)
    owner_id = _owner_profile_id(session, caller.admin_account_id)
    row = admin_paths.create_path(
        session,
        AdminPathCreateForm(
            title=body.title, summary=body.summary, field=body.field, cover_url=body.cover_url
        ),
        caller.admin_account_id,
    )
    path = session.scalars(select(Path).where(Path.slug == row.slug)).one()
    path.owner_id = owner_id  # always a draft: the model never sets a status (ADR 0017)
    session.add(
        AiCreatedPathRecord(path_id=path.id, token_id=caller.token_id, created_at=clock.now())
    )
    session.flush()
    _write_path_fields(session, path, body, caller.admin_account_id)
    slugs: dict[str, str] = {}
    for index, topic in enumerate(body.topics):
        with _located(f"topics.{index}"):
            slugs[topic.ref] = _write_topic(session, path.id, topic, slugs)
    return path, [AiCreatedTopic(ref=ref, slug=slug) for ref, slug in slugs.items()]


def _write_path_fields(session: Session, path: Path, body: AiPathCreateBody, admin_id: int) -> None:
    """Audience, hours and links through the admin and editor services, so their rules and
    error codes apply (`invalid_hours`, `invalid_url`, `link_host_mismatch`)."""
    sent = body.model_dump(include={"audience", "hours"}, exclude_none=True)
    if sent:
        form = AdminPathUpdateForm.model_validate(sent)
        update_service.update_path(session, path.slug, form, admin_id)
    if body.links:
        links_service.replace_links(session, path.id, body.links)


def _owner_profile_id(session: Session, admin_id: int) -> int:
    """The admin's trainer profile; 409 `needs_trainer_profile` when it was deleted."""
    profile_id = session.scalar(
        select(Trainer.id).where(Trainer.user_id == admin_id).order_by(Trainer.id).limit(1)
    )
    if profile_id is None:
        raise ApiError(409, "needs_trainer_profile", "The token's admin has no trainer profile.")
    return profile_id


def _write_topic(session: Session, path_id: int, topic: AiTopicBody, slugs: dict[str, str]) -> str:
    """Create one node after the slug its `comes_after` ref got, then its levels."""
    parent = slugs[topic.comes_after] if topic.comes_after else None
    node = topics_service.create_topic(
        session, path_id, CreateTopicBody(kind=topic.kind, title=topic.title, comes_after=parent)
    )
    for position, level in enumerate(topic.levels):
        with _located(f"levels.{position}"):
            levels_service.put_level(session, path_id, node.slug, position + 1, level)
            for number, resource in enumerate(level.resources):
                with _located(f"resources.{number}"):
                    resources_service.create_resource(
                        session, path_id, node.slug, position + 1, resource
                    )
    return node.slug


def check_structure(body: AiPathCreateBody) -> None:
    """The rules the shapes cannot say: refs, order, levels of a fork, resources per call."""
    seen: set[str] = set()
    for index, topic in enumerate(body.topics):
        where = f"topics.{index}"
        if topic.ref in seen:
            raise _refusal("unknown_ref", "A ref is used twice.", f"{where}.ref", "duplicate")
        if topic.comes_after is not None and topic.comes_after not in seen:
            raise _refusal(
                "unknown_ref",
                "comes_after must name an earlier item of the list.",
                f"{where}.comes_after",
                "unknown_ref",
            )
        if topic.kind != "topic" and topic.levels:
            raise _refusal(
                "no_levels", "A fork or milestone has no levels.", f"{where}.levels", "no_levels"
            )
        seen.add(topic.ref)
    total = sum(len(level.resources) for topic in body.topics for level in topic.levels)
    if total > MAX_RESOURCES_PER_CALL:
        raise _refusal(
            "too_many_resources",
            f"A call holds at most {MAX_RESOURCES_PER_CALL} resources.",
            "topics",
            "too_many_resources",
        )


def _refusal(code: str, message: str, field: str, reason: str) -> ApiError:
    return ApiError(422, code, message, {field: reason})


@contextmanager
def _located(prefix: str) -> Iterator[None]:
    """Re-raise an editor `ApiError` with its `fields` keys prefixed by where the call put it
    (`topics.2.levels.0.resources.1` + `url`); an error without fields is keyed by the prefix."""
    try:
        yield
    except ApiError as error:
        fields = {f"{prefix}.{key}": reason for key, reason in error.fields.items()}
        raise ApiError(
            error.status, error.code, error.message, fields or {prefix: error.code}, error.headers
        ) from error
