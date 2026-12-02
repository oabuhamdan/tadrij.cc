# seo

Search visibility (roadmap item 23, feature `public-html`; ADR 0011). The API composes the HTML
of every public page, plus `sitemap.xml`, `robots.txt`, the favicon and the web manifest. No
tables, no migration, no seed. The share-preview images (`og/...`) and PNG icons are added by
feature `share-previews`, the progress-card page by `progress-card`.

## Endpoints (all public, read only; other methods: 403 `csrf_failed` / 405)
| Endpoint | Answer |
|---|---|
| `GET /api/seo/page/{address}` (`?topic=<slug>`) | `text/html`: the app shell with the page's head and a plain summary. `address` is the URL path without the leading slash; `en/...` is English. |
| `GET /api/seo/sitemap.xml` | `application/xml`, `Cache-Control: public, max-age=300`. |
| `GET /api/seo/robots.txt` | `text/plain`, `public, max-age=3600`; ends with `Sitemap: <PUBLIC_BASE_URL>/sitemap.xml`. |
| `GET /api/seo/favicon.svg`, `GET /api/seo/manifest.webmanifest` | The brand mark as an SVG tile; the manifest (Arabic, rtl, one SVG icon). `public, max-age=86400`. |

The web server maps the real addresses onto these (`frontend/nginx/nginx.conf.template`).

## Route table (`routes.py`)
Arabic is unprefixed, English is under `/en`: home, `roadmaps`, `trainers`, `courses`, `live`,
`calendar`, `contact`, `privacy`, `terms`, and one slug under `roadmaps`, `trainers`, `courses`,
`live`. Static pages take title and description from `STATIC_PAGES` (home: the brand tagline).
`?topic=<slug>` on a path renders that topic (canonical `.../roadmaps/<slug>?topic=<slug>`); a
malformed value is ignored, an unknown topic is 404.

## Status rules
- 200: a public page. 404: unknown route, malformed or unknown slug, a `coming_soon` path, a
  session of a draft path, an unknown topic. 410: a `draft` path, a `draft` or `in_review` course.
  A 410 reveals only that a slug exists (design decision: no title or content of it is ever
  shown). 404 and 410 pages carry the same shell, `noindex` (meta and `X-Robots-Tag`), a generic
  title and no canonical. A path or course that turns draft goes from 200 to 410 after the cache
  time, without a deploy.
- 503 `service_unavailable` (JSON envelope): the shell cannot be read or lacks a marker; the web
  server then serves the plain shell.

## What a page contains
Head: `<title>` (`<page> · <brand>`, at most 70 characters), description (at most 160, cut at a
word), canonical, `hreflang` `ar`, `en`, `x-default`, Open Graph, X card, JSON-LD, icon and
manifest links, Google and Bing verification tags on the two home pages only and only when set.
Elements the app updates later carry `data-seo` (`title`, `description`, `robots`, `canonical`,
`alternate-ar`, `alternate-en`, `alternate-default`). Body: breadcrumb, one `h1`, the summary and
the children as links (path: topics in route order and the owner; lists: first 50; trainer:
role, field, owned live paths; course: summary, about, lessons count, trainer; session: date and
trainer, never the join link). JSON-LD: `WebSite` and `Organization` on home, `BreadcrumbList` on
every detail page, `Course` on a course, `Person` on a trainer.

## Escaping
Every dynamic value goes through `escape.py`: `escape` for text and attributes, `json_ld` for
script blocks (`json.dumps`, then `<`, `>`, `&`, U+2028/2029 as `\u` escapes, so `</script>` and
`<!--` cannot appear). Links are built from validated slugs; the only origin is `PUBLIC_BASE_URL`.
Draft and unpublished rows are never read into a page, the sitemap or structured data.

## Caching and cost
Rendered pages are cached 30 s in process per (address, topic), 1000 entries at most, and the
shell 30 s (a failed refresh keeps the last copy, retried after 5 s), both on the app clock.
`ETag` (hash of the HTML) with `If-None-Match` gives 304 for a 200 page; `Cache-Control:
no-cache`. Queries per page are fixed (path 2, trainer 2, course 1, session 1, list 1, static
0, sitemap 4), never one per topic or row. List pages show at most 50 children (`LIST_CAP`);
the sitemap carries everything, capped at 50,000 URLs (a warning is logged beyond).

## Settings
`BRAND_NAME_AR/EN` (1..40), `BRAND_TAGLINE_AR/EN` (1..160), `BRAND_MARK` (1..2 characters),
`GOOGLE_SITE_VERIFICATION`, `BING_SITE_VERIFICATION` (up to 100 of `A-Za-z0-9_-`),
`WEB_SHELL_URL` (an http(s) URL, or a file path in tests; 3 s timeout), `LEGAL_REVIEWED`, and
`PUBLIC_BASE_URL` (the origin of every canonical, sitemap and structured-data URL, never the
request's `Host`). The favicon and manifest colours are the tokens' `--color-brand`,
`--color-surface` and `--color-ground` (constants in `icons.py`).

## Files
`router.py` (HTTP, caching), `page_service.py` (`render_page`: route, status, content),
`content.py` (database reads, public rows only), `routes.py`, `meta.py` (`PageMeta`, head),
`body.py`, `structured_data.py`, `escape.py`, `shell.py`, `cache.py`, `sitemap.py`, `robots.py`,
`icons.py`, `brand.py`, `words.py`. Tests: `tests/test_seo_page.py`, `tests/test_seo_crawl.py`.
