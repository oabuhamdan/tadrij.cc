"""Response shapes of the trainer directory: never ids, timestamps or display order."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized

Specialty = Literal["frontend", "backend", "data", "devops"]
LinkKind = Literal["linkedin", "github", "x", "youtube", "website"]
Portrait = Literal[
    "p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10", "p11", "p12"
]


class OwnedPathRef(BaseModel):
    """A live path a trainer owns, as the card's owner badge names it."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class _TrainerBase(BaseModel):
    """The fields a trainer shows on both the directory card and the profile."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized
    role: Localized
    specialty: Specialty
    portrait: Portrait | None
    photo_url: str | None
    expertise: list[Localized]


class TrainerCard(_TrainerBase):
    """One trainer in the directory."""

    owned_paths: list[OwnedPathRef]


class TrainerTopicRef(BaseModel):
    """A topic stop of an owned path, by title only."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class TrainerOwnedPath(BaseModel):
    """A live path a trainer owns, as the profile's "path she owns" card shows it."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    topic_count: int
    topics: list[TrainerTopicRef]


class TrainerLinkOut(BaseModel):
    """A social link of a trainer: the kind and its https URL."""

    model_config = ConfigDict(extra="forbid")

    kind: LinkKind
    url: str


class TrainerProfile(_TrainerBase):
    """One trainer's public profile (P10)."""

    years_experience: int | None
    bio: Localized | None
    links: list[TrainerLinkOut]
    owned_paths: list[TrainerOwnedPath]
