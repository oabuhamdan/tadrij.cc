"""Auth endpoints under `/api/auth` (HTTP only; the rules are in `service.py`)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.auth import service
from app.auth.schemas import SignInForm, SignUpForm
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


def _sign_in_limit(request: Request) -> None:
    """`AUTH_ATTEMPTS_PER_MINUTE` sign-ins per client address, counted before validation."""
    service.limit_sign_in_by_address(request, _settings(request))


@router.post("/sign-in", dependencies=[Depends(_sign_in_limit)])
def sign_in(
    form: SignInForm,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: Annotated[Settings, Depends(_settings)],
) -> ViewerOut:
    """Sign the browser in with email and password (new `masar_session` cookie); 401
    `invalid_credentials` whichever was wrong, 429 when throttled by address or by email."""
    return ViewerOut(viewer=service.sign_in(session, form, request, response, settings))


@router.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response, session: SessionDep) -> None:
    """End the browser's session and clear its cookie; 204 also when already signed out."""
    service.sign_out(session, request, response)
