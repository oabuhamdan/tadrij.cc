"""Auth endpoints under `/api/auth` (HTTP only; the rules are in `service.py`)."""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse

from app.auth import email_service, google_service, service
from app.auth.google import GoogleSignInError
from app.auth.models import Account
from app.auth.policies import CurrentAccountDep
from app.auth.schemas import (
    ForgotPasswordAccepted,
    ForgotPasswordForm,
    ResetPasswordForm,
    SignInForm,
    SignUpForm,
    VerifyEmailForm,
)
from app.contact.mailer import Mailer, mailer_for
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError, ApiErrorBody
from app.core.rate_limit import client_address, enforce_limit
from app.core.settings import Settings
from app.site.schemas import ViewerOut

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(public)])


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _mailer(request: Request) -> Mailer:
    """The app's mailer, built on first use and kept on `app.state` like the contact feature."""
    state = request.app.state
    if not hasattr(state, "mailer"):
        state.mailer = mailer_for(state.settings)
    mailer: Mailer = state.mailer
    return mailer


MailerDep = Annotated[Mailer, Depends(_mailer)]
SettingsDep = Annotated[Settings, Depends(_settings)]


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
    mailer: MailerDep,
    background: BackgroundTasks,
) -> ViewerOut:
    """Create an account and sign the browser in (cookie `tadrij_session`); 409 if the email
    already has an account. A confirmation mail goes out after the response."""

    def mail_confirmation(account: Account) -> None:
        email_service.queue_verification(settings, mailer, background, account)

    viewer = service.sign_up(session, form, request, response, settings, mail_confirmation)
    return ViewerOut(viewer=viewer)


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
    """Sign the browser in with email and password (new `tadrij_session` cookie); 401
    `invalid_credentials` whichever was wrong, 429 when throttled by address or by email."""
    return ViewerOut(viewer=service.sign_in(session, form, request, response, settings))


@router.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response, session: SessionDep) -> None:
    """End the browser's session and clear its cookie; 204 also when already signed out."""
    service.sign_out(session, request, response)


def _address_limit(bucket: str) -> Callable[[Request], None]:
    """A dependency allowing `AUTH_ATTEMPTS_PER_MINUTE` requests per client address in `bucket`."""

    def check(request: Request) -> None:
        limit = _settings(request).auth_attempts_per_minute
        enforce_limit(request, bucket, client_address(request), limit)

    return check


@router.post(
    "/verify-email",
    status_code=204,
    dependencies=[Depends(_address_limit("verify-email"))],
    responses={400: {"model": ApiErrorBody, "description": "`invalid_token`"}},
)
def verify_email(form: VerifyEmailForm, session: SessionDep, settings: SettingsDep) -> None:
    """Confirm the address behind a mailed token (again is fine); 400 `invalid_token` for a
    bad, tampered or expired one."""
    email_service.verify_email(session, settings, form.token)


@router.post(
    "/resend-verification",
    status_code=204,
    responses={
        503: {"model": ApiErrorBody, "description": "`mail_unavailable`"},
        429: {"model": ApiErrorBody, "description": "`rate_limited`: one a minute"},
    },
)
def resend_verification(
    account: CurrentAccountDep,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    mailer: MailerDep,
) -> None:
    """Mail the signed-in account a new confirmation link (once a minute); nothing when it is
    already confirmed; 401 when signed out."""
    email_service.resend_verification(session, request, settings, mailer, account.id)


@router.post(
    "/forgot-password", status_code=202, dependencies=[Depends(_address_limit("forgot-password"))]
)
def forgot_password(
    form: ForgotPasswordForm,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    mailer: MailerDep,
    background: BackgroundTasks,
) -> ForgotPasswordAccepted:
    """Mail a reset link when the address has an account; the same 202 body either way."""
    email_service.forgot_password(session, request, settings, mailer, background, form)
    return ForgotPasswordAccepted()


@router.post(
    "/reset-password",
    status_code=204,
    dependencies=[Depends(_address_limit("reset-password"))],
    responses={400: {"model": ApiErrorBody, "description": "`invalid_token`"}},
)
def reset_password(form: ResetPasswordForm, session: SessionDep, settings: SettingsDep) -> None:
    """Set a new password with a mailed token; ends every session of the account. 400
    `invalid_token` for a bad, expired or used token; 422 for a password the policy refuses."""
    email_service.reset_password(session, settings, form)


def _google_enabled(settings: SettingsDep) -> None:
    """404 when no Google client keys are configured (the feature is off)."""
    if not settings.google_sign_in_enabled:
        raise ApiError(404, "not_found", "Not found.")


@router.get(
    "/google/start",
    status_code=302,
    dependencies=[Depends(_google_enabled), Depends(_address_limit("google-start"))],
    response_class=RedirectResponse,
)
def google_start(
    settings: SettingsDep, next: Annotated[str | None, Query(max_length=1024)] = None
) -> RedirectResponse:
    """Redirect to Google, keeping a signed state cookie and the safe `next`."""
    return google_service.start(settings, next)


@router.get(
    "/google/callback",
    status_code=302,
    dependencies=[Depends(_google_enabled), Depends(_address_limit("google-callback"))],
    response_class=RedirectResponse,
)
def google_callback(
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    code: Annotated[str | None, Query(max_length=2048)] = None,
    state: Annotated[str | None, Query(max_length=512)] = None,
) -> RedirectResponse:
    """Finish Google sign-in and redirect; any failure redirects to `/sign-in?error=google`."""
    try:
        return google_service.finish(session, request, settings, code, state)
    except GoogleSignInError as error:
        return google_service.failure(settings, str(error))
