"""Auth endpoints under `/api/auth` (HTTP only; the rules are in `service.py`)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.auth import service
from app.auth.schemas import SignUpForm
from app.core.access import public
from app.core.db import SessionDep
from app.core.rate_limit import client_address, enforce_limit
from app.core.settings import Settings
from app.site.schemas import ViewerOut

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(public)])


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _sign_up_limit(request: Request) -> None:
    """`AUTH_ATTEMPTS_PER_MINUTE` sign-ups per client address, counted before validation."""
    limit = _settings(request).auth_attempts_per_minute
    enforce_limit(request, "sign-up", client_address(request), limit)


@router.post("/sign-up", status_code=201, dependencies=[Depends(_sign_up_limit)])
def sign_up(
    form: SignUpForm,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: Annotated[Settings, Depends(_settings)],
) -> ViewerOut:
    """Create an account and sign the browser in (cookie `masar_session`); 409 if the email
    already has an account."""
    return ViewerOut(viewer=service.sign_up(session, form, request, response, settings))
