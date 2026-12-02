"""HTTP of the progress card: the learner's share control and the public card.

The account always comes from the session, never from the URL, so one learner can neither read
nor delete another's card. Every answer is `no-store`: the link and the card must never be
served from a cache after sharing is turned off.
"""

import re
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.auth.policies import CurrentAccountDep
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.settings import Settings
from app.onboarding.service import live_path_by_slug
from app.progress_share import service
from app.progress_share.schemas import PublicCard, ShareState
from app.roadmaps.models import Path
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["progress-card"])

NO_STORE = {"Cache-Control": "no-store"}
MAX_SLUG_LENGTH = 64
_SLUG = re.compile(SLUG_PATTERN)


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(_settings)]


def _well_formed(slug: str) -> bool:
    return len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug) is not None


def _live_path(session: SessionDep, slug: str) -> Path:
    """A live path; a malformed, unknown, draft or coming-soon slug is one 404."""
    path = live_path_by_slug(session, slug) if _well_formed(slug) else None
    if path is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return path


@router.get("/me/paths/{slug}/share")
def get_share(
    session: SessionDep,
    account: CurrentAccountDep,
    settings: SettingsDep,
    response: Response,
    slug: str,
) -> ShareState:
    """Whether the signed-in learner shares this path, the link and the live level reached."""
    response.headers.update(NO_STORE)
    path = _live_path(session, slug)
    return service.share_state(session, account.id, path, settings.public_base_url)


@router.put("/me/paths/{slug}/share", status_code=200)
def put_share(
    session: SessionDep,
    account: CurrentAccountDep,
    settings: SettingsDep,
    response: Response,
    slug: str,
) -> ShareState:
    """Turn the card on: 201 with a new link, 200 with the same link when it is already on,
    409 `nothing_to_share` before the first completed level."""
    response.headers.update(NO_STORE)
    path = _live_path(session, slug)
    result = service.enable(session, account.id, path, settings.public_base_url)
    if isinstance(result, service.Refusal):
        raise ApiError(409, result.value, "Finish a level on this path before sharing it.")
    state, created = result
    response.status_code = 201 if created else 200
    return state


@router.delete("/me/paths/{slug}/share", status_code=204)
def delete_share(session: SessionDep, account: CurrentAccountDep, slug: str) -> Response:
    """Turn the card off; the old link stops working at once. 204 also when there was none."""
    if _well_formed(slug):
        service.revoke(session, account.id, slug)
    return Response(status_code=204, headers=NO_STORE)


@router.get("/progress-cards/{token}", dependencies=[Depends(public)])
def get_card(session: SessionDep, response: Response, token: str) -> PublicCard:
    """A public card by its token; a malformed, unknown or revoked token is one 404."""
    response.headers.update(NO_STORE)
    card = service.public_card(session, token)
    if card is None:
        raise ApiError(
            404, "card_not_found", "This card is not available any more.", headers=NO_STORE
        )
    return card
