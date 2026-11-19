"""Request shapes of the auth endpoints; responses reuse the shell's `ViewerOut`.

The limits match the frontend's sign-up checks (spec feature 1 "Backend contract").
"""

import unicodedata
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints
from pydantic_core import PydanticCustomError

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
]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=EMAIL_MIN, max_length=EMAIL_MAX
    ),
    AfterValidator(_mail_address),
]
# Never trimmed: spaces are part of a password.
Password = Annotated[str, StringConstraints(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)]


class SignUpForm(BaseModel):
    """What the sign-up tab sends: the name to show, the email to sign in with, a password."""

    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName
    email: Email
    password: Password
