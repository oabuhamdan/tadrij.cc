"""The favicon and the web manifest, drawn from the brand settings.

The colours are the values of `frontend/src/design-system/tokens.css`: `--color-brand` for the
tile, `--color-surface` for the glyph, `--color-ground` for the manifest background.
PNG icons arrive with feature `share-previews` (one renderer for icons and share images).
"""

import json
from xml.sax.saxutils import escape as xml_escape

from app.seo.brand import Brand

BRAND_COLOUR = "#0E6B6B"  # --color-brand
GLYPH_COLOUR = "#FFFFFF"  # --color-surface
BACKGROUND_COLOUR = "#F5F7F6"  # --color-ground


def build_favicon(brand: Brand) -> str:
    """An SVG tile in the brand colour with the brand mark as its glyph (mark XML-escaped)."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f'<rect width="64" height="64" rx="14" fill="{BRAND_COLOUR}"/>'
        f'<text x="32" y="46" font-size="40" font-family="sans-serif" font-weight="700" '
        f'text-anchor="middle" fill="{GLYPH_COLOUR}">{xml_escape(brand.mark)}</text>'
        "</svg>"
    )


def build_manifest(brand: Brand) -> str:
    """The web app manifest (Arabic, right to left: the site's first language)."""
    manifest = {
        "name": brand.name_ar,
        "short_name": brand.name_ar,
        "description": brand.tagline_ar,
        "lang": "ar",
        "dir": "rtl",
        "start_url": "/",
        "display": "standalone",
        "theme_color": BRAND_COLOUR,
        "background_color": BACKGROUND_COLOUR,
        "icons": [{"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml"}],
    }
    return json.dumps(manifest, ensure_ascii=False)
