"""Shapes of the public "Missing in Arabic" list: one English-only resource with where it sits."""

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.roadmap_map.schemas import DepthName, ResourceKind


class MissingPathRef(BaseModel):
    """The live path the resource belongs to."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class MissingTopicRef(BaseModel):
    """The topic (step of the path) the resource belongs to."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class MissingResource(BaseModel):
    """An English-only resource; `url` is null only if the stored address fails the https check."""

    model_config = ConfigDict(extra="forbid")

    kind: ResourceKind
    title: Localized
    url: str | None


class MissingArabicItem(BaseModel):
    """One row of the page: the resource, its path, topic and depth."""

    model_config = ConfigDict(extra="forbid")

    path: MissingPathRef
    topic: MissingTopicRef
    depth: DepthName
    resource: MissingResource
