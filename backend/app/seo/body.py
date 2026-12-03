"""The plain semantic summary a page carries inside `#root` (one `h1`, text, lists of links).

It is what a crawler or a reader without scripts sees; the app replaces it on start. All dynamic
text is escaped; links are site paths we build ourselves from validated slugs.
"""

from app.seo.brand import Lang
from app.seo.content import Item, PageContent, Section
from app.seo.escape import escape
from app.seo.routes import public_path
from app.seo.words import WORDS


def _href(lang: Lang, path: str) -> str:
    bare, separator, query = path.partition("?")
    return escape(f"{public_path(lang, bare)}{separator}{query}")


def _link(lang: Lang, item: Item) -> str:
    note = f" - {escape(item.note)}" if item.note else ""
    return f'<a href="{_href(lang, item.path)}">{escape(item.title)}</a>{note}'


def _breadcrumbs(lang: Lang, content: PageContent) -> str:
    words = WORDS[lang]
    if not content.crumbs:
        return ""
    trail = [Item("/", words.home), *content.crumbs]
    entries = "".join(f"<li>{_link(lang, item)}</li>" for item in trail)
    return f'<nav aria-label="{escape(words.breadcrumb)}"><ol>{entries}</ol></nav>'


def _section(section: Section) -> str:
    """A heading, its paragraph and its bullets, all as escaped text (never links)."""
    text = f"<p>{escape(section.text)}</p>" if section.text else ""
    bullets = "".join(f"<li>{escape(bullet)}</li>" for bullet in section.bullets)
    listing = f"<ul>{bullets}</ul>" if bullets else ""
    return f"<section><h2>{escape(section.heading)}</h2>{text}{listing}</section>"


def render_body(lang: Lang, content: PageContent) -> str:
    """The summary of a 200 page: breadcrumb, `h1`, summary, details and children as links."""
    parts = [_breadcrumbs(lang, content), f"<h1>{escape(content.heading)}</h1>"]
    parts.append(f"<p>{escape(content.summary)}</p>")
    parts += [f"<p>{escape(paragraph)}</p>" for paragraph in content.paragraphs]
    parts += [f"<p>{escape(label)}: {escape(value)}</p>" for label, value in content.facts]
    if content.owner is not None:
        parts.append(f"<p>{escape(content.owner_label)}: {_link(lang, content.owner)}</p>")
    if content.items:
        entries = "".join(f"<li>{_link(lang, item)}</li>" for item in content.items)
        parts.append(f"<h2>{escape(content.items_heading)}</h2><ul>{entries}</ul>")
    parts += [_section(section) for section in content.sections]
    return "<main>" + "".join(part for part in parts if part) + "</main>"


def render_error_body(lang: Lang, status: int) -> str:
    """The body of a 404 or 410 page: a generic heading, one sentence and a link home."""
    words = WORDS[lang]
    title, text = (
        (words.gone_title, words.gone_text)
        if status == 410
        else (words.not_found_title, words.not_found_text)
    )
    home = f'<a href="{_href(lang, "/")}">{escape(words.home)}</a>'
    return f"<main><h1>{escape(title)}</h1><p>{escape(text)}</p><p>{home}</p></main>"
