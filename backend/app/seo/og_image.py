"""Draws the share-preview card (1200x630) and the PNG icons with Pillow, locally.

Nothing is fetched and no image is stored: the font file comes from the API image's packages
(`OG_FONT_PATH`). Arabic is shaped and ordered right to left by Pillow's RAQM layout (HarfBuzz
and FriBiDi); text of both scripts mixed in one title goes through the same bidi algorithm.

Cost is bounded three ways (ADR 0011): the text fed to the layout is cut at 200 characters,
at most `MAX_CONCURRENT_RENDERS` images are drawn at once (a request waiting longer than
`BUSY_WAIT_SECONDS` gets `Busy`), and finished PNGs sit in a 128-entry LRU cache, about 60 KB
each, so well under 10 MB per worker. `stats()` reports renders and cache hits.
"""

import logging
import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.seo import og_style as style
from app.seo.brand import Brand, Lang

log = logging.getLogger(__name__)

MAX_CONCURRENT_RENDERS = 2
BUSY_WAIT_SECONDS = 5.0
CACHE_ENTRIES = 128
ELLIPSIS = "…"

Font = ImageFont.FreeTypeFont


@dataclass(frozen=True)
class Card:
    """What a preview says: the page title and one line under it (either may be empty)."""

    title: str
    subline: str = ""


@dataclass(frozen=True)
class RenderStats:
    """How many images were drawn and how many requests the cache answered."""

    renders: int
    cache_hits: int


class Busy(Exception):
    """Both render slots stayed taken for the whole wait."""


# --- fonts and text measuring -------------------------------------------------------------


@lru_cache(maxsize=32)
def _font(path: str, size: int) -> Font:
    """The font at `size`; in development a missing file falls back to Pillow's built-in one."""
    if Path(path).is_file():
        return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    log.warning("OG_FONT_PATH is not a file; share images use the built-in font (no Arabic)")
    fallback = ImageFont.load_default(size)
    if not isinstance(fallback, ImageFont.FreeTypeFont):
        raise RuntimeError("Pillow was built without FreeType")
    return fallback


def _options(font: Font, lang: Lang) -> dict[str, str]:
    """Direction and language for RAQM text calls (the basic layout accepts neither)."""
    if getattr(font, "layout_engine", None) != ImageFont.Layout.RAQM:
        return {}
    return {"direction": "rtl" if lang == "ar" else "ltr", "language": lang}


def _width(text: str, font: Font, lang: Lang) -> float:
    return float(font.getlength(text, **_options(font, lang)))  # type: ignore[arg-type]


def _fit_one_line(text: str, font: Font, lang: Lang, width: int) -> str:
    """`text` cut with an ellipsis so that it is at most `width` pixels wide."""
    if _width(text, font, lang) <= width:
        return text
    cut = text
    while cut and _width(cut + ELLIPSIS, font, lang) > width:
        cut = cut[:-1]
    return cut.rstrip() + ELLIPSIS


def _break_word(word: str, font: Font, lang: Lang, width: int) -> list[str]:
    """Split one word wider than a line into pieces that each fit."""
    pieces, current = [], ""
    for char in word:
        if current and _width(current + char, font, lang) > width:
            pieces.append(current)
            current = ""
        current += char
    return [*pieces, current]


def _wrap(text: str, font: Font, lang: Lang, width: int) -> list[str]:
    """Greedy word wrap of `text` into lines at most `width` wide."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if _width(candidate, font, lang) <= width:
            current = candidate
            continue
        if current:
            lines.append(current)
        *whole, current = _break_word(word, font, lang, width)
        lines.extend(whole)
    return [*lines, current] if current else lines


def _title_lines(text: str, lang: Lang, font_path: str, width: int) -> tuple[Font, list[str]]:
    """The largest title font whose wrapped text fits 3 lines; at the smallest, 3 lines and
    an ellipsis on the third (design note: share preview title)."""
    text = " ".join(text.split())[: style.MAX_TEXT_CHARS]
    for size in style.TITLE_SIZES:
        font = _font(font_path, size)
        lines = _wrap(text, font, lang, width)
        if len(lines) <= style.TITLE_MAX_LINES:
            return font, lines
    kept = lines[: style.TITLE_MAX_LINES]
    last = " ".join(lines[style.TITLE_MAX_LINES - 1 :])
    kept[-1] = _fit_one_line(last, font, lang, width)
    return font, kept


# --- drawing ------------------------------------------------------------------------------


def _draw_text(
    draw: ImageDraw.ImageDraw,
    origin: tuple[float, float],
    text: str,
    font: Font,
    lang: Lang,
    colour: str,
) -> None:
    """Draw `text` with its top at `origin[1]`, starting at the start edge `origin[0]`
    (the left for English, the right for Arabic)."""
    anchor = "ra" if lang == "ar" else "la"
    draw.text(origin, text, font=font, fill=colour, anchor=anchor, **_options(font, lang))  # type: ignore[arg-type]


def _draw_mark(
    draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], mark: str, font_path: str
) -> None:
    """The brand mark centred in `box` by its ink (not its line box, which sits low for Arabic)."""
    size = round((box[3] - box[1]) * style.ICON_GLYPH_RATIO)
    font = _font(font_path, size)
    options = _options(font, "ar")
    left, top, right, bottom = draw.textbbox((0, 0), mark, font=font, anchor="la", **options)  # type: ignore[arg-type]
    x = (box[0] + box[2]) / 2 - (left + right) / 2
    y = (box[1] + box[3]) / 2 - (top + bottom) / 2
    draw.text((x, y), mark, font=font, fill=style.SURFACE, anchor="la", **options)  # type: ignore[arg-type]


def render_card(card: Card, lang: Lang, brand: Brand, font_path: str) -> bytes:
    """The 1200x630 preview of `card` as PNG bytes; mark and text start at the right for Arabic."""
    image = Image.new("RGB", (style.CARD_WIDTH, style.CARD_HEIGHT), style.GROUND)
    draw = ImageDraw.Draw(image)
    rtl = lang == "ar"
    width = style.CARD_WIDTH - 2 * style.MARGIN
    start = style.CARD_WIDTH - style.MARGIN if rtl else style.MARGIN

    tile_left = start - style.MARK_TILE if rtl else start
    tile = (tile_left, style.MARGIN, tile_left + style.MARK_TILE, style.MARGIN + style.MARK_TILE)
    draw.rounded_rectangle(tile, style.MARK_RADIUS, fill=style.BRAND)
    _draw_mark(draw, tile, brand.mark, font_path)
    name_font = _font(font_path, style.BRAND_NAME_SIZE)
    name_x = tile_left - 24 if rtl else tile_left + style.MARK_TILE + 24
    name_top = style.MARGIN + (style.MARK_TILE - style.BRAND_NAME_SIZE) // 2 - 6
    _draw_text(draw, (name_x, name_top), brand.name(lang), name_font, lang, style.BRAND)

    font, lines = _title_lines(card.title, lang, font_path, width)
    step = round(font.size * style.TITLE_LINE_GAP)
    for number, line in enumerate(lines):
        _draw_text(draw, (start, style.TITLE_TOP + number * step), line, font, lang, style.INK)
    if card.subline:
        small = _font(font_path, style.SUBLINE_SIZE)
        subline = _fit_one_line(
            " ".join(card.subline.split())[: style.MAX_TEXT_CHARS], small, lang, width
        )
        _draw_text(draw, (start, style.SUBLINE_TOP), subline, small, lang, style.TEXT_MUTED)

    bar_top = style.CARD_HEIGHT - style.BAR_HEIGHT
    draw.rectangle((0, bar_top, style.CARD_WIDTH, style.CARD_HEIGHT), fill=style.AMBER)
    return _png(image)


def render_icon(size: int, brand: Brand, font_path: str) -> bytes:
    """A square PNG of `size` pixels: the brand mark on the brand colour."""
    image = Image.new("RGB", (size, size), style.BRAND)
    _draw_mark(ImageDraw.Draw(image), (0, 0, size, size), brand.mark, font_path)
    return _png(image)


def _png(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG", compress_level=6)
    return buffer.getvalue()


# --- limits: gate, cache, stats -----------------------------------------------------------


class PreviewCache:
    """Draws images behind a concurrency gate and keeps the newest 128 in an LRU."""

    def __init__(self) -> None:
        self._slots = threading.BoundedSemaphore(MAX_CONCURRENT_RENDERS)
        self._lock = threading.Lock()
        self._images: OrderedDict[Hashable, bytes] = OrderedDict()
        self._renders = 0
        self._hits = 0

    def get_or_render(self, key: Hashable, render: Callable[[], bytes]) -> bytes:
        """The cached image for `key`, else `render()` in a free slot (`Busy` after 5 s)."""
        with self._lock:
            cached = self._images.get(key)
            if cached is not None:
                self._images.move_to_end(key)
                self._hits += 1
                return cached
        if not self._slots.acquire(timeout=BUSY_WAIT_SECONDS):
            raise Busy
        try:
            image = render()
        finally:
            self._slots.release()
        with self._lock:
            self._renders += 1
            self._images[key] = image
            self._images.move_to_end(key)
            while len(self._images) > CACHE_ENTRIES:
                self._images.popitem(last=False)
        return image

    def hold_slots(self) -> list[bool]:
        """Take every render slot without waiting (tests use it to make the gate busy);
        release with `release_slots`."""
        return [self._slots.acquire(blocking=False) for _ in range(MAX_CONCURRENT_RENDERS)]

    def release_slots(self, taken: list[bool]) -> None:
        """Give back the slots `hold_slots` took."""
        for got in taken:
            if got:
                self._slots.release()

    def stats(self) -> RenderStats:
        """Renders done and cache hits so far in this process."""
        with self._lock:
            return RenderStats(self._renders, self._hits)


PREVIEWS = PreviewCache()


def stats() -> RenderStats:
    """Renders and cache hits of this process (the counter the tests read)."""
    return PREVIEWS.stats()
