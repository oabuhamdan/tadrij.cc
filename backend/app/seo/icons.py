"""The favicon and the web manifest, drawn from the brand settings.

The colours are the values of `frontend/src/design-system/tokens.css`: `--color-brand` for the
tile, `--color-surface` for the glyph, `--color-ground` for the manifest background.
The PNG icons are drawn by `og_image` (one renderer for icons and share images); the colours
live in `og_style`.
"""

import json
from xml.sax.saxutils import escape as xml_escape

from app.seo import og_style
from app.seo.brand import Brand

BRAND_COLOUR = og_style.BRAND
GLYPH_COLOUR = og_style.SURFACE
BACKGROUND_COLOUR = og_style.GROUND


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
        "icons": [
            {"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml"},
        ],
    }
    return json.dumps(manifest, ensure_ascii=False)
