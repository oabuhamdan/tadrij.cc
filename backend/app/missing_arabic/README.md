# missing_arabic

The public "Missing in Arabic" list (user decision 2026-12-11): every linked resource marked
English only, so the community is motivated to write or record the Arabic version. No table of its
own; it reads `resources.language` (added by migration `resource-language`, feature `roadmap_map`).

## Endpoint
- `GET /api/missing-arabic?limit&offset&path=<slug>` (public; `path` keeps one live path, used by the path page): `Page[{path {slug, title}, topic {slug, title},
  depth essentials|practitioner|mastery, resource {kind, title, url}}]`. `limit` 1..100 (default 20),
  `offset` 0..10000; a bad value is 422 in the `{code, message, fields}` envelope.

## Rules
- The page is the public section `missing-arabic` (`site_sections`, migration `missing-arabic-nav`): an admin can switch it off, which removes its menu link, page and sitemap entry; this JSON list stays public.
- Only resources with `language = 'en'` on `topic` nodes of `live` paths; draft and coming-soon
  paths never appear. Nothing private is selected (no ids, owners or emails).
- Order: path `display_order, slug`, then topic route position (`step, step_position`), depth,
  resource position. The page groups the flat rows by path; a group can continue on the next page.
- Two statements per request (count and rows). The partial index `ix_resources_english` keeps the
  filter cheap.
- `url` is re-checked with `validate_user_url`; a bad stored value gives `null` and a log line with the
  resource id only.

Files: `router.py` (HTTP), `service.py` (rules), `schemas.py`. Tests: `tests/test_missing_arabic.py`.
