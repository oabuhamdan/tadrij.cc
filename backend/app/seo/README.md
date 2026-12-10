# seo

Search visibility (roadmap item 23, feature `public-html`; ADR 0011). The API composes the HTML
of every public page, plus `sitemap.xml`, `robots.txt`, the favicon, the web manifest, the PNG
icons and the share-preview images (feature `share-previews`). No tables, no migration, no seed.
The progress-card page (`p/<token>`) and its preview (`og/progress/<token>.png`) come from
`progress-card` (see `app/progress_share/README.md`): never cached, `noindex, nofollow`, no `ETag`.

## Endpoints (all public, read only; other methods: 403 `csrf_failed` / 405)
| Endpoint | Answer |
|---|---|
| `GET /api/seo/page/{address}` (`?topic=<slug>`) | `text/html`: the app shell with the page's head and a plain summary. `address` is the URL path without the leading slash; `en/...` is English. |
| `GET /api/seo/sitemap.xml` | `application/xml`, `Cache-Control: public, max-age=300`. |
| `GET /api/seo/robots.txt` | `text/plain`, `public, max-age=3600`; ends with `Sitemap: <PUBLIC_BASE_URL>/sitemap.xml`. |
| `GET /api/seo/favicon.svg`, `GET /api/seo/manifest.webmanifest` | The brand mark as an SVG tile; the manifest (Arabic, rtl, the 192 and 512 PNG icons and the SVG). `public, max-age=86400`. |
| `GET /api/seo/icons/{apple-touch-icon,icon-192,icon-512}.png` | Square PNG of 180, 192, 512 pixels: the brand mark on the brand colour. Other names: 404 `not_found`. `public, max-age=86400`. |
| `GET /api/seo/og/site.png`, `og/path/{slug}.png`, `og/topic/{path}/{topic}.png`, `og/trainer/{slug}.png`, `og/progress/{token}.png` (`?lang=ar|en`, default `ar`, else 422) | `image/png` 1200x630 share preview, `public, max-age=3600` (progress card: `no-store`), `ETag` (304 on `If-None-Match`, no drawing). Unknown, malformed, draft or coming-soon slug: 404 `not_found`. |

The web server maps the real addresses onto these (`frontend/nginx/nginx.conf.template`).

## Route table (`routes.py`)
Arabic is unprefixed, English is under `/en`: home, `roadmaps`, `trainers`, `courses`, `live`,
`calendar`, `contact`, `privacy`, `terms`, and one slug under `roadmaps`, `trainers`, `courses`,
`live`. Static pages take title and description from `STATIC_PAGES` (home: the brand tagline); `missing-arabic` is one of them (feature `missing_arabic`).
`roadmaps/<path>/<topic>` is a topic page (ADR 0014; `contributions` is reserved and stays the
app's page, so it is 404 here). `?topic=<slug>` on a path address renders the same topic page
with its canonical on the topic page address; a malformed value is ignored, an unknown topic
is 404.

## Status rules
- 200: a public page. 404: unknown route, malformed or unknown slug, a `coming_soon` path, a
  session of a draft path, an unknown topic. 410: a `draft` path, a `draft` or `in_review` course.
  A topic page is 404 for a fork, a milestone or an unknown topic, and follows its path's
  status (404 coming soon, 410 draft). A 410 reveals only that a slug exists (design decision: no title or content of it is ever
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
the children as links (path: topics in route order, each linking to its topic page, and the
owner; lists: first 50; trainer: role, field, owned live paths; topic: one `h2` section per
written level with its summary, hours, outcomes and resource titles, and per level a "From the
community" list of at most 5 accepted, not hidden contribution titles as plain text, never
links; course: summary, about, lessons count, trainer; session: date and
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
no-cache`. Queries per page are fixed (path 2, topic 6, trainer 2, course 1, session 1, list 1,
static 0, sitemap 5), never one per topic or row. List pages show at most 50 children (`LIST_CAP`);
the sitemap carries everything, capped at 50,000 URLs (a warning is logged beyond). It lists
the topic pages (kind `topic` only) of live paths last, so the cap trims them first.

## Settings
`BRAND_NAME_AR/EN` (1..40), `BRAND_TAGLINE_AR/EN` (1..160), `BRAND_MARK` (1..2 characters),
`GOOGLE_SITE_VERIFICATION`, `BING_SITE_VERIFICATION` (up to 100 of `A-Za-z0-9_-`),
`WEB_SHELL_URL` (an http(s) URL, or a file path in tests; 3 s timeout), `OG_FONT_PATH`, `LEGAL_REVIEWED`, and
`PUBLIC_BASE_URL` (the origin of every canonical, sitemap and structured-data URL, never the
request's `Host`). The favicon and manifest colours are the tokens' `--color-brand`,
`--color-surface` and `--color-ground` (constants in `og_style.py`).

## Share previews and icons (`og_*.py`)
`og_image.py` draws with Pillow, locally (nothing is fetched, nothing stored): brand-mark tile and
brand name, the title (largest of 80..42 px that fits 3 lines, else 3 lines with an ellipsis; input
cut at 200 characters), a subline (path: field and owner; topic: path title and "Topic n of m";
trainer: role and field), an amber bar. Arabic starts at the right with the tile at the right;
shaping and bidi run through RAQM (HarfBuzz and FriBiDi), so mixed Arabic and Latin titles order
correctly. `og_content.py` reads public rows only (fixed queries: path 1, topic 2, trainer 1) and
builds a cache key from the source's `updated_at` and the text itself (trainers have no
`updated_at`). `og_style.py` holds the colours (equal to `tokens.css`, tested) and layout sizes.
`og_router.py` is HTTP only; its routes join `router.py`'s.
- Font: `OG_FONT_PATH` (DejaVu Sans Bold from the image's `fonts-dejavu-core`; the image also
  installs `libfribidi0`). Production refuses to start without the file; in development a missing
  file falls back to Pillow's built-in font (no Arabic) and logs a warning.
- Limits: at most 2 images drawn at once per process; a request waiting more than 5 s gets 503
  `busy` (`Retry-After: 5`); 128-entry LRU per process (a PNG is about 20 to 60 KB, so under 8 MB
  per worker, 2 workers in the image); rate limit bucket `og`, 120 per minute per client, 429
  `rate_limited`. `og_image.stats()` returns renders and cache hits (read by the tests).
- Pages: `og:image` and `twitter:image` point at the matching preview (path, topic, trainer; every
  other page the site default), with `og:image:width` 1200, `og:image:height` 630 and
  `og:image:alt` and `twitter:image:alt` (the page title).

## Files
`router.py` (HTTP, caching), `page_service.py` (`render_page`: route, status, content),
`content.py` (database reads, public rows only), `routes.py`, `meta.py` (`PageMeta`, head),
`body.py`, `structured_data.py`, `escape.py`, `shell.py`, `cache.py`, `sitemap.py`, `robots.py`,
`icons.py`, `brand.py`, `words.py`, `etag.py`, `og_image.py`, `og_content.py`, `og_style.py`,
`og_router.py`. Tests: `tests/test_seo_page.py`, `tests/test_seo_crawl.py`, `tests/test_seo_og.py`.
