"""Request and response shapes of Contact Us, with the limits of spec feature `contact`."""

import re
import unicodedata
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

MAX_NAME = 80
MAX_EMAIL = 254
MAX_LOCAL_PART = 64
MIN_MESSAGE = 10
MAX_MESSAGE = 4000


class ContactSubject(StrEnum):
    """What the message is about (design P11 subject list), in the design's order."""

    course_question = "course_question"
    become_trainer = "become_trainer"
    technical = "technical"
    suggestion = "suggestion"


def _invalid_format() -> PydanticCustomError:
    # The `_pattern_mismatch` suffix makes the error envelope report `invalid_format`.
    return PydanticCustomError("string_pattern_mismatch", "invalid format")


# Controls plus the Unicode line and paragraph separators (U+2028, U+2029): mail header code
# treats every one of them as a line break, so none may reach a header.
_LINE_BREAKING_CATEGORIES = frozenset({"Cc", "Zl", "Zp"})

# RFC 5322 dot-atom: no `<`, `>`, `,` or quotes, so `formataddr` writes exactly one address.
_LOCAL_PART = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*")
# An ASCII DNS label (after punycode): letters, digits, inner hyphens, at most 63 characters.
_DOMAIN_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")


def _has_control_character(value: str, allowed: str = "") -> bool:
    return any(unicodedata.category(c) == "Cc" and c not in allowed for c in value)


def _breaks_a_header_line(value: str) -> bool:
    """True when the value holds a character that mail header code reads as a line break."""
    return any(unicodedata.category(c) in _LINE_BREAKING_CATEGORIES for c in value)


def _ascii_domain(domain: str) -> str | None:
    """The domain in punycode (`مثال.كوم` -> `xn--mgbh0fb.xn--fhbei`), None when not a domain.

    Mail headers are ASCII, so an internationalised domain is sent in its ASCII form; the
    stdlib `idna` codec (IDNA 2003) refuses characters a domain may not hold.
    """
    try:
        ascii_domain = domain.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    labels = ascii_domain.split(".")
    if len(labels) < 2 or not all(_DOMAIN_LABEL.fullmatch(label) for label in labels):
        return None
    return ascii_domain


def _ascii_email(value: str) -> str | None:
    """The address with an ASCII domain, or None unless it is one `@` between a dot-atom
    local part of 1..64 characters and a domain of two or more labels."""
    if value.count("@") != 1:
        return None
    local, domain = value.split("@")
    if len(local) > MAX_LOCAL_PART or _LOCAL_PART.fullmatch(local) is None:
        return None
    ascii_domain = _ascii_domain(domain)
    if ascii_domain is None:
        return None
    address = f"{local}@{ascii_domain}"
    return address if len(address) <= MAX_EMAIL else None


class ContactMessageIn(BaseModel):
    """A contact message as typed on the page (strings are stripped before length checks)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=MAX_NAME)
    email: str = Field(min_length=3, max_length=MAX_EMAIL)
    subject: ContactSubject
    message: str = Field(min_length=MIN_MESSAGE, max_length=MAX_MESSAGE)
    language: Literal["ar", "en"] = "ar"

    @field_validator("message", mode="before")
    @classmethod
    def _normalise_line_breaks(cls, value: object) -> object:
        """CRLF and CR become LF, so a browser's line breaks count once."""
        if isinstance(value, str):
            return value.replace("\r\n", "\n").replace("\r", "\n")
        return value

    @field_validator("name")
    @classmethod
    def _name_has_no_control_character(cls, value: str) -> str:
        """Refuse CR, LF, U+2028/U+2029, other controls and `=?`: the name goes into mail
        headers, where `=?...?=` would be read as a MIME encoded word, not as typed text."""
        if _breaks_a_header_line(value) or "=?" in value:
            raise _invalid_format()
        return value

    @field_validator("email")
    @classmethod
    def _email_is_an_address(cls, value: str) -> str:
        """Keep a valid address with its domain in punycode, so the header stays ASCII."""
        address = _ascii_email(value)
        if address is None:
            raise _invalid_format()
        return address

    @field_validator("message")
    @classmethod
    def _message_has_only_text(cls, value: str) -> str:
        """Allow line feeds and tabs; refuse every other control character."""
        if _has_control_character(value, allowed="\n\t"):
            raise _invalid_format()
        return value


class ContactSent(BaseModel):
    """The answer to a delivered message."""

    status: Literal["sent"] = "sent"
