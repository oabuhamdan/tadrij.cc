"""The brand as the pages, the favicon and the structured data show it (settings `BRAND_*`)."""

from dataclasses import dataclass
from typing import Literal

from app.core.settings import Settings

Lang = Literal["ar", "en"]
LANGUAGES: tuple[Lang, ...] = ("ar", "en")


@dataclass(frozen=True)
class Brand:
    """The brand name and tagline in both languages and the glyph of the icon."""

    name_ar: str
    name_en: str
    tagline_ar: str
    tagline_en: str
    mark: str

    def name(self, lang: Lang) -> str:
        """The brand name in `lang`."""
        return self.name_ar if lang == "ar" else self.name_en

    def tagline(self, lang: Lang) -> str:
        """The one-line tagline in `lang`."""
        return self.tagline_ar if lang == "ar" else self.tagline_en


def brand_of(settings: Settings) -> Brand:
    """The brand `settings` configures."""
    return Brand(
        name_ar=settings.brand_name_ar,
        name_en=settings.brand_name_en,
        tagline_ar=settings.brand_tagline_ar,
        tagline_en=settings.brand_tagline_en,
        mark=settings.brand_mark,
    )
