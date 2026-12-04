"""Helpers shared by the `seo` tests: a shell fixture, a head and body reader, a clock mover."""

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any

SHELL = (
    '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
    "<title>placeholder</title>"
    '<link rel="icon" href="/favicon.ico" sizes="48x48">'
    '<link rel="icon" href="/favicon-32x32.png" sizes="32x32" type="image/png">'
    '<link rel="icon" href="/favicon-16x16.png" sizes="16x16" type="image/png">'
    '<link rel="apple-touch-icon" href="/apple-touch-icon.png">'
    '<link rel="manifest" href="/manifest.webmanifest">'
    "<!--tadrij:head--></head>"
    '<body><div id="root"><!--tadrij:body--></div><script src="/boot.js"></script></body></html>'
)


@dataclass
class Page:
    """The parts of a rendered page the tests assert on."""

    title: str = ""
    metas: dict[str, str] = field(default_factory=dict)
    links: list[dict[str, str]] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    list_items: list[str] = field(default_factory=list)
    hrefs: list[str] = field(default_factory=list)
    html_attrs: dict[str, str] = field(default_factory=dict)
    script_count: int = 0


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.page = Page()
        self._open: str | None = None
        self._buffer = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name: value or "" for name, value in attrs}
        if tag == "html":
            self.page.html_attrs = values
        elif tag == "meta":
            key = values.get("name") or values.get("property") or ""
            self.page.metas[key] = values.get("content", "")
        elif tag == "link":
            self.page.links.append(values)
        elif tag == "a":
            self.page.hrefs.append(values.get("href", ""))
        elif tag == "script":
            self.page.script_count += 1
        elif tag in ("title", "h1", "li"):
            self._open, self._buffer = tag, ""

    def handle_data(self, data: str) -> None:
        if self._open:
            self._buffer += data

    def handle_endtag(self, tag: str) -> None:
        if tag != self._open:
            return
        if tag == "title":
            self.page.title = self._buffer
        elif tag == "h1":
            self.page.headings.append(self._buffer)
        else:
            self.page.list_items.append(self._buffer)
        self._open = None


def read_page(html: str) -> Page:
    """Parse a page into its title, meta tags, links, headings and list items."""
    reader = _Reader()
    reader.feed(html)
    return reader.page


def json_ld_blocks(html: str) -> list[Any]:
    """The JSON-LD blocks of a page, each parsed; fails if one is not valid JSON."""
    found = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
    for body in found:
        assert "</" not in body and "<!--" not in body
    return [json.loads(body) for body in found]


def link(page: Page, rel: str, hreflang: str | None = None) -> str:
    """The href of the `<link rel=...>` (with `hreflang`) of a page."""
    for item in page.links:
        if item.get("rel") == rel and item.get("hreflang") == hreflang:
            return item["href"]
    raise AssertionError(f"no link rel={rel} hreflang={hreflang}")
