"""Progress endpoints under `/api/me/paths/{slug}` (design notes `n_unlock`, `n_depth`)."""

import re

from fastapi import APIRouter

from app.auth.policies import CurrentAccountDep
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.my_roadmap import service
from app.my_roadmap.current_path import current_path_slug
from app.my_roadmap.schemas import ChoiceForm, CurrentPath, Progress
from app.onboarding.schemas import Depth
from app.onboarding.service import live_path_by_slug
from app.roadmaps.models import Path
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["my-roadmap"])

_SLUG = re.compile(SLUG_PATTERN)
MAX_SLUG_LENGTH = 64

_REFUSALS: dict[service.Refusal, tuple[int, str]] = {
    service.Refusal.topic_not_found: (404, "This topic does not exist on the path."),
    service.Refusal.topic_not_at_depth: (409, "This topic is not on the map at your target depth."),
    service.Refusal.level_not_found: (404, "This level is not written yet."),
    service.Refusal.topic_locked: (409, "Finish the topics before this one first."),
    service.Refusal.previous_level_missing: (409, "Complete the previous level first."),
    service.Refusal.later_level_done: (409, "A deeper level of this topic is completed."),
    service.Refusal.next_topic_started: (409, "A topic after this one has been started."),
    service.Refusal.fork_locked: (409, "Finish the topics before this fork first."),
}


def _well_formed(slug: str) -> bool:
    """True for 1..64 characters of the slug pattern."""
    return len(slug) <= MAX_SLUG_LENGTH and bool(_SLUG.fullmatch(slug))


def _live_path(session: SessionDep, slug: str) -> Path:
    """A live path; a malformed, unknown, draft or coming-soon slug is one 404."""
    path = live_path_by_slug(session, slug) if _well_formed(slug) else None
    if path is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return path


def _answer(result: Progress | service.Refusal) -> Progress:
    """The progress, or the refusal as the error envelope."""
    if isinstance(result, Progress):
        return result
    if result is service.Refusal.invalid_choice:
        raise ApiError(
            422, "validation_error", "Choose one of the branches.", {"topic": "invalid_choice"}
        )
    status, message = _REFUSALS[result]
    raise ApiError(status, result.value, message)


@router.get("/me/roadmap")
def get_current_path(session: SessionDep, account: CurrentAccountDep) -> CurrentPath:
    """The slug of the path the student's page opens (latest saved target, else first live)."""
    return CurrentPath(slug=current_path_slug(session, account.id))


@router.get("/me/paths/{slug}/progress")
def get_progress(session: SessionDep, account: CurrentAccountDep, slug: str) -> Progress:
    """The signed-in account's progress on a live path."""
    return service.progress(session, account.id, _live_path(session, slug))


@router.put("/me/paths/{slug}/topics/{topic}/levels/{depth}")
def put_level(
    session: SessionDep, account: CurrentAccountDep, slug: str, topic: str, depth: Depth
) -> Progress:
    """Mark a level complete (idempotent)."""
    path = _live_path(session, slug)
    if not _well_formed(topic):
        return _answer(service.Refusal.topic_not_found)
    return _answer(service.complete_level(session, account.id, path, topic, depth))


@router.delete("/me/paths/{slug}/topics/{topic}/levels/{depth}")
def delete_level(
    session: SessionDep, account: CurrentAccountDep, slug: str, topic: str, depth: Depth
) -> Progress:
    """Undo a completed level (idempotent) unless later work depends on it."""
    path = _live_path(session, slug)
    if not _well_formed(topic):
        return _answer(service.Refusal.topic_not_found)
    return _answer(service.undo_level(session, account.id, path, topic, depth))


@router.put("/me/paths/{slug}/forks/{fork}/choice")
def put_choice(
    session: SessionDep, account: CurrentAccountDep, slug: str, fork: str, form: ChoiceForm
) -> Progress:
    """Choose or change the branch at a fork."""
    path = _live_path(session, slug)
    if not _well_formed(fork):
        return _answer(service.Refusal.topic_not_found)
    return _answer(service.choose_branch(session, account.id, path, fork, form.topic))
