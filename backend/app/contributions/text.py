"""Sanitising of the text a contributor types: plain text only, no hidden or steering characters."""

import re
import unicodedata

from pydantic_core import PydanticCustomError

# Bidi overrides, embeddings and isolates (U+202A-202E, U+2066-2069) can flip how a title reads.
_BIDI_STEERING = re.compile("[‪-‮⁦-⁩]")
_WHITESPACE_RUN = re.compile(r"\s+")
_LINE_BREAKING = frozenset({"Zl", "Zp"})
_INVISIBLE = frozenset({"Cf", "Zs", "Zl", "Zp", "Cc"})


def _refuse(error_type: str) -> PydanticCustomError:
    # Error types the envelope maps to `too_short`, `too_long` and `invalid_format`.
    return PydanticCustomError(error_type, "invalid text")


def clean_text(value: str, minimum: int, maximum: int, *, one_line: bool) -> str:
    """The NFC-normalised, trimmed text, or a validation error naming why it is refused.

    Control characters (a line feed is kept in multi-line text), line and paragraph
    separators and bidi steering characters are refused, as is text with nothing visible in it.
    `one_line` collapses every run of whitespace to one space (titles).
    """
    text = unicodedata.normalize("NFC", value).replace("\r\n", "\n")
    if _BIDI_STEERING.search(text):
        raise _refuse("string_pattern_mismatch")
    for character in text:
        category = unicodedata.category(character)
        if category in _LINE_BREAKING or (category == "Cc" and character not in "\n\t"):
            raise _refuse("string_pattern_mismatch")
    if one_line:
        text = _WHITESPACE_RUN.sub(" ", text)
    text = text.strip()
    if all(unicodedata.category(character) in _INVISIBLE for character in text):
        raise _refuse("string_too_short")
    if len(text) < minimum:
        raise _refuse("string_too_short")
    if len(text) > maximum:
        raise _refuse("string_too_long")
    return text
