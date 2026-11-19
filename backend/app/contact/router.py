"""Contact Us endpoint: `POST /api/contact` (public, throttled, emails the team)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.contact import service
from app.contact.mailer import Mailer, mailer_for
from app.contact.schemas import ContactMessageIn, ContactSent
from app.core.access import public
from app.core.errors import ApiErrorBody
from app.core.rate_limit import rate_limit
from app.core.settings import Settings

router = APIRouter(tags=["contact"], dependencies=[Depends(public)])


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _mailer(request: Request) -> Mailer:
    """The app's mailer, built on first use and kept on `app.state` (tests read or swap it)."""
    state = request.app.state
    if not hasattr(state, "mailer"):
        state.mailer = mailer_for(state.settings)
    mailer: Mailer = state.mailer
    return mailer


@router.post(
    "/contact",
    dependencies=[Depends(rate_limit("contact", per_minute=5))],
    responses={503: {"model": ApiErrorBody, "description": "The team's mail cannot be reached"}},
)
def send_contact_message(
    body: ContactMessageIn,
    settings: Annotated[Settings, Depends(_settings)],
    mailer: Annotated[Mailer, Depends(_mailer)],
) -> ContactSent:
    """Email the message to the team's inbox; nothing is stored."""
    service.send_contact_message(body, settings, mailer)
    return ContactSent()
