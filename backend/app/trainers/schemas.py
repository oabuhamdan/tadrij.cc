"""Response shapes of the trainer directory: never ids, timestamps or display order."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized

Specialty = Literal["frontend", "backend", "data", "devops"]
Portrait = Literal[
    "p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10", "p11", "p12"
]


class OwnedPathRef(BaseModel):
    """A live path a trainer owns, as the card's owner badge names it."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class TrainerCard(BaseModel):
    """One trainer in the directory."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized
    role: Localized
    specialty: Specialty
    portrait: Portrait | None
    photo_url: str | None
    expertise: list[Localized]
    owned_paths: list[OwnedPathRef]
