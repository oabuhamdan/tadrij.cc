"""The public route table: which addresses have a server-rendered page, and their static copy.

An address is the URL path without the leading slash; Arabic is unprefixed, English lives under
`en/` (ADR 0011). `p/<token>` is a shared progress card (feature `progress-card`).
"""

import re
from dataclasses import dataclass
from typing import Literal

from app.progress_share.service import is_token
from app.roadmaps.reserved import RESERVED_TOPIC_SLUG
from app.seo.brand import Lang
from app.site_sections.keys import SectionKey

Kind = Literal["static", "path", "topic", "trainer", "course", "session", "card"]

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_SLUG_LENGTH = 64
MAX_ADDRESS_LENGTH = 200
ENGLISH_PREFIX = "en"
CARD_SECTION = "p"  # `p/<token>`: a shared progress card (feature `progress-card`)

# Section name -> kind of the page under it (`roadmaps/<slug>` is a path, and so on).
DETAIL_SECTIONS: dict[str, Kind] = {
    "roadmaps": "path",
    "trainers": "trainer",
    "courses": "course",
    "live": "session",
}


@dataclass(frozen=True)
class StaticPage:
    """Title and description of a page with no database content, in Arabic and English.

    A `None` description means "the brand tagline" (home).
    """

    title_ar: str
    title_en: str
    description_ar: str | None
    description_en: str | None


STATIC_PAGES: dict[str, StaticPage] = {
    "": StaticPage("خرائط تعلّم بالعربية", "Learning maps in Arabic", None, None),
    "roadmaps": StaticPage(
        "المسارات",
        "Roadmaps",
        "اختر مسار تعلّم يرسمه مدرّب حقيقي وتصفّحه دون حساب: محطات مرتبة وساعات لكل عمق.",
        "Pick a learning path drawn by a real trainer and browse it without an account: "
        "ordered topics and hours for every depth.",
    ),
    "trainers": StaticPage(
        "المدرّبون",
        "Trainers",
        "تعرّف على المدرّبين الذين يرسمون المسارات ويرافقون طلابها، وعلى مجالات خبرتهم.",
        "Meet the trainers who draw the paths and guide their students, and their fields.",
    ),
    "courses": StaticPage(
        "الدورات",
        "Courses",
        "دورات مصوّرة من مدرّبي المنصة، مرتبطة بمحطات المسارات.",
        "Video courses from our trainers, linked to the topics of the paths.",
    ),
    "live": StaticPage(
        "التدريب المباشر",
        "Live training",
        "جلسات مباشرة مع المدرّبين: الجلسات القادمة وتسجيلات الجلسات السابقة.",
        "Live sessions with the trainers: the upcoming sessions and recordings of past ones.",
    ),
    "calendar": StaticPage(
        "تقويم الجلسات",
        "Live calendar",
        "تقويم الجلسات المباشرة القادمة، يوماً بيوم.",
        "The calendar of upcoming live sessions, day by day.",
    ),
    "contact": StaticPage(
        "تواصل معنا",
        "Contact us",
        "اكتب إلى فريق المنصة: سؤال أو اقتراح أو ملاحظة.",
        "Write to the team: a question, a suggestion or feedback.",
    ),
    "sponsors": StaticPage(
        "الرعاة",
        "Sponsors",
        "ادعم التعلّم المفتوح بالعربية: أين يذهب دعمك، وما المجاني وما قد يتغيّر، وكيف تصبح راعياً.",
        "Back open learning in Arabic: what a sponsorship pays for, what is free and what may "
        "change, and how to become a sponsor.",
    ),
    "missing-arabic": StaticPage(
        "غير متوفر بالعربية",
        "Missing in Arabic",
        "مصادر تعلّم في مساراتنا لا تتوفر إلا بالإنجليزية. اكتب أو سجّل نسختها العربية وساعد غيرك.",
        "Learning resources in our paths that exist only in English. Write or record the Arabic "
        "version and help others learn.",
    ),
    "privacy": StaticPage(
        "سياسة الخصوصية",
        "Privacy policy",
        "كيف نجمع بياناتك ونستخدمها ونحميها.",
        "How we collect, use and protect your data.",
    ),
    "terms": StaticPage(
        "شروط الاستخدام",
        "Terms of use",
        "الشروط التي تحكم استخدام المنصة.",
        "The terms that govern the use of the platform.",
    ),
}


@dataclass(frozen=True)
class Route:
    """A matched public address: its language, kind and the section or slug it names."""

    kind: Kind
    lang: Lang
    name: str  # a STATIC_PAGES key, or the section name of a detail page
    slug: str | None = None  # a slug, or the token of a progress card
    child: str | None = None  # the topic slug of a topic page (ADR 0014)

    @property
    def path(self) -> str:
        """The language-neutral path, `/` for home (`/roadmaps/web-development`)."""
        if self.slug is not None and self.child is not None:
            return f"/{self.name}/{self.slug}/{self.child}"
        if self.slug is not None:
            return f"/{self.name}/{self.slug}"
        return f"/{self.name}" if self.name else "/"


def section_of(route: Route) -> SectionKey | None:
    """The public section a page belongs to (ADR 0015), None for home, legal pages and cards.

    Paths and topics have the section name `roadmaps`, which can never be hidden.
    """
    try:
        return SectionKey(route.name)
    except ValueError:
        return None


def language_of(address: str) -> Lang:
    """`en` when the address is under the English prefix, else Arabic (also for bad addresses)."""
    return "en" if address == ENGLISH_PREFIX or address.startswith(ENGLISH_PREFIX + "/") else "ar"


def is_card_address(address: str) -> bool:
    """True for any address under `p/` (progress cards), well formed or not: those pages are
    never cached, so turning a card off takes effect at once."""
    if language_of(address) == "en":
        address = address.removeprefix(ENGLISH_PREFIX + "/")
    return address.startswith(CARD_SECTION + "/")


def is_slug(value: str) -> bool:
    """True for a well-formed slug (the same pattern the database enforces)."""
    return len(value) <= MAX_SLUG_LENGTH and SLUG.fullmatch(value) is not None


def parse_address(address: str) -> Route | None:
    """The route an address names, or `None` for an unknown route or a malformed slug.

    One trailing slash is tolerated; the canonical address has none.
    """
    if len(address) > MAX_ADDRESS_LENGTH:
        return None
    trimmed = address[:-1] if address.endswith("/") else address
    parts = trimmed.split("/") if trimmed else []
    lang = language_of(trimmed)
    if lang == "en":
        parts = parts[1:]
    if not parts:
        return Route("static", lang, "")
    if len(parts) == 1 and parts[0] in STATIC_PAGES and parts[0]:
        return Route("static", lang, parts[0])
    if len(parts) == 2 and parts[0] == CARD_SECTION and is_token(parts[1]):
        return Route("card", lang, CARD_SECTION, parts[1])
    if len(parts) == 2 and parts[0] in DETAIL_SECTIONS and is_slug(parts[1]):
        return Route(DETAIL_SECTIONS[parts[0]], lang, parts[0], parts[1])
    if len(parts) == 3 and parts[0] == "roadmaps" and is_slug(parts[1]) and is_slug(parts[2]):
        if parts[2] == RESERVED_TOPIC_SLUG:
            return None
        return Route("topic", lang, parts[0], parts[1], parts[2])
    return None


def public_path(lang: Lang, path: str) -> str:
    """`path` under the language's prefix: `/en/roadmaps/x` for English, unchanged for Arabic."""
    if lang == "ar":
        return path
    return f"/{ENGLISH_PREFIX}" if path == "/" else f"/{ENGLISH_PREFIX}{path}"
