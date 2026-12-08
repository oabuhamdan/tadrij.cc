"""Shapes of the path links write (O03 tab "Path links"); no ids."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.media import MAX_URL_LENGTH
from app.core.schema_limits import shown_limits
from app.roadmap_map.schemas import LinkKind

MAX_LINKS = 10
MAX_LABEL_LENGTH = 80
# A guard against huge bodies; the 2048 rule itself is `invalid_url` from `validate_user_url`.
MAX_RAW_URL_LENGTH = 4096

LinkLabel = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_LABEL_LENGTH)
]


class LinkLabelEdit(BaseModel):
    """A link label in both languages, each 1..80 characters after trimming."""

    model_config = ConfigDict(extra="forbid")

    ar: LinkLabel
    en: LinkLabel


class PathLinkEdit(BaseModel):
    """One link of the path as the editor sends and receives it; its list order is its position."""

    model_config = ConfigDict(extra="forbid")

    kind: LinkKind
    label: LinkLabelEdit
    url: Annotated[
        str,
        StringConstraints(max_length=MAX_RAW_URL_LENGTH),
        shown_limits(None, MAX_URL_LENGTH),
    ]


class PathLinksBody(BaseModel):
    """Request body: the whole list of links, 0 to 10."""

    model_config = ConfigDict(extra="forbid")

    links: list[PathLinkEdit] = Field(max_length=MAX_LINKS)


class PathLinksOut(BaseModel):
    """Response: the saved links in order."""

    model_config = ConfigDict(extra="forbid")

    links: list[PathLinkEdit]
