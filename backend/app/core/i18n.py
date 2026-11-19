"""Bilingual content as one value: `Localized` carries the Arabic and English text together."""

from pydantic import BaseModel, ConfigDict


class Localized(BaseModel):
    """A text in both site languages; the frontend picks the reader's language."""

    model_config = ConfigDict(extra="forbid")

    ar: str
    en: str
