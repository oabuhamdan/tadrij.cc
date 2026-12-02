"""Colours and layout of the share-preview image and the PNG icons, in one place.

The colours are values of `frontend/src/design-system/tokens.css` (the tokens file stays the
source; `tests/test_seo_og.py` asserts these equal it). Sizes are pixels of the 1200x630 card.
"""

# design tokens
BRAND = "#0E6B6B"  # --color-brand
INK = "#0F3B3A"  # --color-ink (titles)
GROUND = "#F5F7F6"  # --color-ground (background)
SURFACE = "#FFFFFF"  # --color-surface (glyph on the brand colour)
TEXT_MUTED = "#5B6B6E"  # --color-text-muted (subline)
AMBER = "#F4A340"  # --color-amber (accent bar)

# layout of the card
CARD_WIDTH = 1200
CARD_HEIGHT = 630
MARGIN = 72
MARK_TILE = 96  # the brand-mark tile at the top
MARK_RADIUS = 22
BAR_HEIGHT = 18  # accent bar along the bottom edge
TITLE_TOP = 210
TITLE_MAX_LINES = 3
TITLE_SIZES = (80, 72, 64, 56, 48, 42)  # tried from the largest; the smallest then truncates
TITLE_LINE_GAP = 1.25  # line height as a multiple of the font size
SUBLINE_TOP = 536
SUBLINE_SIZE = 36
BRAND_NAME_SIZE = 40
MAX_TEXT_CHARS = 200  # input to the layout is cut here, so cost does not grow with the title

# icons
ICON_SIZES = {"apple-touch-icon": 180, "icon-192": 192, "icon-512": 512}
ICON_GLYPH_RATIO = 0.5  # of the side; keeps the glyph inside a maskable icon's safe zone
