"""Shapes of the level and resource editor (O03 "levels"): bodies in, `LevelEdit` out.

Required bilingual texts are trimmed, NFC-normalised and bounded per language; an optional
text may be left out, null or blank in both languages (the both-or-neither rule is in
`resources_service`). Class names are unique to this feature so the generated API types stay apart.
"""

from functools import partial
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.contributions.text import clean_text
from app.core.i18n import Localized
from app.core.media import MAX_URL_LENGTH
from app.core.schema_limits import shown_limits
from app.path_editor.schemas import ParentRef
from app.roadmap_map.schemas import NodeKind, ResourceKind, ResourceLanguage

MAX_HOURS = 500
MAX_CHECKLIST = 10
MAX_STEPS = 10
MAX_RESOURCE_LINKS = 5
MAX_LINK_LABEL = 80
MAX_RESOURCE_TITLE = 160
MAX_META = 160
MAX_CHECKLIST_ITEM = 200
MAX_STEP = 200
MAX_LEVEL_SUMMARY = 300
MAX_ABOUT = 500
MAX_DONE_WHEN = 300
MAX_TIP = 300
MAX_RAW_TEXT = 2000  # a guard against huge bodies; the real limit runs after trimming
MAX_RAW_URL = 4096  # the 2048 rule itself is `invalid_url` from `validate_user_url`

LevelState = Literal["unavailable", "complete", "needs_details"]
RawText = StringConstraints(max_length=MAX_RAW_TEXT)


def _clean_required(maximum: int, one_line: bool, value: str) -> str:
    return clean_text(value, 1, maximum, one_line=one_line)


def _clean_optional(maximum: int, one_line: bool, value: str | None) -> str | None:
    """Blank or null means "not filled"."""
    if value is None or not value.strip():
        return None
    return clean_text(value, 1, maximum, one_line=one_line)


Line80 = Annotated[
    str,
    RawText,
    AfterValidator(partial(_clean_required, MAX_LINK_LABEL, True)),
    shown_limits(1, MAX_LINK_LABEL),
]
Line160 = Annotated[
    str,
    RawText,
    AfterValidator(partial(_clean_required, MAX_RESOURCE_TITLE, True)),
    shown_limits(1, MAX_RESOURCE_TITLE),
]
Line200 = Annotated[
    str,
    RawText,
    AfterValidator(partial(_clean_required, MAX_CHECKLIST_ITEM, True)),
    shown_limits(1, MAX_CHECKLIST_ITEM),
]
Block300 = Annotated[
    str,
    RawText,
    AfterValidator(partial(_clean_required, MAX_LEVEL_SUMMARY, False)),
    shown_limits(1, MAX_LEVEL_SUMMARY),
]
MaybeLine160 = Annotated[
    str | None,
    RawText,
    AfterValidator(partial(_clean_optional, MAX_META, True)),
    shown_limits(1, MAX_META),
]
MaybeBlock300 = Annotated[
    str | None,
    RawText,
    AfterValidator(partial(_clean_optional, MAX_DONE_WHEN, False)),
    shown_limits(1, MAX_DONE_WHEN),
]
MaybeBlock500 = Annotated[
    str | None,
    RawText,
    AfterValidator(partial(_clean_optional, MAX_ABOUT, False)),
    shown_limits(1, MAX_ABOUT),
]
UserUrl = Annotated[
    str, StringConstraints(max_length=MAX_RAW_URL), shown_limits(None, MAX_URL_LENGTH)
]


class _Pair(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EditorLine80(_Pair):
    """A one-line text in both languages, each 1..80 characters."""

    ar: Line80
    en: Line80


class EditorLine160(_Pair):
    """A one-line text in both languages, each 1..160 characters."""

    ar: Line160
    en: Line160


class EditorLine200(_Pair):
    """A one-line text in both languages, each 1..200 characters."""

    ar: Line200
    en: Line200


class EditorBlock300(_Pair):
    """A text in both languages, each 1..300 characters."""

    ar: Block300
    en: Block300


class EditorMaybeLine160(_Pair):
    """An optional one-line text, 1..160 characters per language when filled."""

    ar: MaybeLine160 = None
    en: MaybeLine160 = None


class EditorMaybeBlock300(_Pair):
    """An optional text, 1..300 characters per language when filled."""

    ar: MaybeBlock300 = None
    en: MaybeBlock300 = None


class EditorMaybeBlock500(_Pair):
    """An optional text, 1..500 characters per language when filled."""

    ar: MaybeBlock500 = None
    en: MaybeBlock500 = None


class LevelBody(BaseModel):
    """Create or update one level: summary, hours and the whole checklist (replaced)."""

    model_config = ConfigDict(extra="forbid")

    summary: EditorBlock300
    hours: Annotated[int, Field(ge=1, le=MAX_HOURS)]
    checklist: Annotated[list[EditorLine200], Field(max_length=MAX_CHECKLIST)]


class ResourceLinkBody(BaseModel):
    """One extra labelled link of a resource's details."""

    model_config = ConfigDict(extra="forbid")

    label: EditorLine80
    url: UserUrl


class ResourceBody(BaseModel):
    """Create or replace a resource; `url` is required unless the kind is `project`.

    `language` is the language of the linked material; leaving it out means `ar` (a replace
    sets every field, so an omitted `language` resets an `en` resource to `ar`). A `project`
    is always stored as `ar`.
    """

    model_config = ConfigDict(extra="forbid")

    kind: ResourceKind
    language: Annotated[
        ResourceLanguage,
        Field(
            description="Language the linked material is written or spoken in: `ar` (default) "
            "or `en`. Mark material that exists only in English as `en`; the site flags it and "
            "lists it on the public page that asks the community for an Arabic version."
        ),
    ] = "ar"
    title: EditorLine160
    meta: EditorMaybeLine160 | None = None
    url: UserUrl | None = None
    about: EditorMaybeBlock500 | None = None
    steps: Annotated[list[EditorLine200], Field(max_length=MAX_STEPS)] = []
    links: Annotated[list[ResourceLinkBody], Field(max_length=MAX_RESOURCE_LINKS)] = []
    done_when: EditorMaybeBlock300 | None = None
    tip: EditorMaybeBlock300 | None = None


class ResourceLinkEdit(BaseModel):
    """An extra link of a resource as the editor shows it."""

    model_config = ConfigDict(extra="forbid")

    label: Localized
    url: str


class ResourceEdit(BaseModel):
    """A resource with every field and its readiness (`complete`, `detail_count` 0..5)."""

    model_config = ConfigDict(extra="forbid")

    id: int
    kind: ResourceKind
    language: ResourceLanguage
    title: Localized
    meta: Localized | None
    url: str | None
    about: Localized | None
    steps: list[Localized]
    links: list[ResourceLinkEdit]
    done_when: Localized | None
    tip: Localized | None
    complete: bool
    detail_count: int


class LevelEdit(BaseModel):
    """One of the three depths of a topic; an unoffered depth has no texts and no resources."""

    model_config = ConfigDict(extra="forbid")

    depth: Literal[1, 2, 3]
    offered: bool
    state: LevelState
    summary: Localized | None
    hours: int | None
    checklist: list[Localized]
    resources: list[ResourceEdit]


class TopicEditorOut(BaseModel):
    """A topic with its three levels for the level editor; `levels` is empty for a fork."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    kind: NodeKind
    title: Localized
    comes_after: list[ParentRef]
    levels: list[LevelEdit]
