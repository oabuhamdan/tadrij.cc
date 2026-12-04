"""Request shapes of the auth endpoints; responses reuse the shell's `ViewerOut`.

The limits match the frontend's checks (spec features 1 `sign-up` and 2 `sign-in`).
"""

import unicodedata
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, StringConstraints
from pydantic_core import PydanticCustomError


class Role(StrEnum):
    """A role stored on an account (table `account_role`, ADR 0006); student and owner are not
    stored: every account is a student, owner follows from owning a path."""

    trainer = "trainer"
    admin = "admin"


DISPLAY_NAME_MAX = 80
EMAIL_MIN, EMAIL_MAX, EMAIL_LOCAL_MAX = 3, 254, 64
PASSWORD_MIN, PASSWORD_MAX = 8, 128


def _is_control(char: str) -> bool:
    return unicodedata.category(char) == "Cc"


def _no_control_characters(value: str) -> str:
    """Refuse tabs, newlines, bells and other control characters in a name (reason `invalid`)."""
    if any(_is_control(char) for char in value):
        raise ValueError("Control characters are not allowed.")
    return value


def _has_visible_character(value: str) -> str:
    """Refuse a name made only of spaces and invisible format characters (zero-width space,
    joiners), which would show blank; reason `too_short`, as for an all-spaces name."""
    if all(_is_invisible(char) for char in value):
        raise PydanticCustomError("string_too_short", "Enter a name.")
    return value


def _is_invisible(char: str) -> bool:
    return unicodedata.category(char) in {"Cc", "Cf", "Zs", "Zl", "Zp"}


def normalise_email(value: str) -> str:
    """The one stored form of an email, used by sign-up and sign-in alike: trimmed, Unicode
    NFC, case-folded (so upper and lower Greek sigma, "ß" and "SS", composed and decomposed "é"
    match), then lower-cased, because case folding maps a few scripts (Cherokee) to upper case
    and the table checks `email = lower(email)`."""
    composed = unicodedata.normalize("NFC", value.strip())
    return unicodedata.normalize("NFC", composed.casefold().lower())


def _normalised_email(value: object) -> object:
    """`normalise_email` before the length checks, so they count the stored characters."""
    return normalise_email(value) if isinstance(value, str) else value


def _required(value: str) -> str:
    """An empty value is reported as `missing`, like an absent one (sign-in contract)."""
    if not value:
        raise PydanticCustomError("missing", "Field required")
    return value


def _mail_address(value: str) -> str:
    """One `@`, a local part of 1..64, a dotted domain of non-empty labels, no spaces or
    control characters; else reason `invalid_format` (the `_pattern_mismatch` suffix)."""
    local, _, domain = value.partition("@")
    labels = domain.split(".")
    well_formed = (
        value.count("@") == 1
        and 1 <= len(local) <= EMAIL_LOCAL_MAX
        and len(labels) >= 2
        and all(labels)
        and not any(char.isspace() or _is_control(char) for char in value)
    )
    if not well_formed:
        raise PydanticCustomError("email_pattern_mismatch", "Enter an email like name@example.com.")
    return value


DisplayName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=DISPLAY_NAME_MAX),
    AfterValidator(_no_control_characters),
    AfterValidator(_has_visible_character),
]
Email = Annotated[
    str,
    BeforeValidator(_normalised_email),
    StringConstraints(min_length=EMAIL_MIN, max_length=EMAIL_MAX),
    AfterValidator(_mail_address),
]
# Sign-in checks no format, so the sign-up policy is not revealed (spec feature 2).
SignInEmail = Annotated[
    str,
    BeforeValidator(_normalised_email),
    StringConstraints(max_length=EMAIL_MAX),
    AfterValidator(_required),
]
# Never trimmed: spaces are part of a password.
Password = Annotated[str, StringConstraints(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)]
SignInPassword = Annotated[
    str, StringConstraints(max_length=PASSWORD_MAX), AfterValidator(_required)
]


class SignUpForm(BaseModel):
    """What the sign-up tab sends: the name to show, the email to sign in with, a password."""

    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName
    email: Email
    password: Password


class SignInForm(BaseModel):
    """What the sign-in tab sends: the email and password of an existing account."""

    model_config = ConfigDict(extra="forbid")

    email: SignInEmail
    password: SignInPassword


class VerifyEmailForm(BaseModel):
    """What the `/verify-email` page sends: the token from the mailed link."""

    model_config = ConfigDict(extra="forbid")

    token: Annotated[str, StringConstraints(max_length=4096)]


class ForgotPasswordForm(BaseModel):
    """What the forgot-password page sends: the address to mail a reset link to."""

    model_config = ConfigDict(extra="forbid")

    email: Email


class ResetPasswordForm(BaseModel):
    """What the reset page sends: the token from the mailed link and the new password, under
    the sign-up password policy."""

    model_config = ConfigDict(extra="forbid")

    token: Annotated[str, StringConstraints(max_length=4096)]
    password: Password


class ForgotPasswordAccepted(BaseModel):
    """The one answer of forgot-password, whether or not the address has an account."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["accepted"] = "accepted"
