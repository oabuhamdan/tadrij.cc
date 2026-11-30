# roadmaps

The public catalogue of learning paths (P02). Item 5 (`roadmap-map`) and later items build on `paths`.

## Endpoint
- `GET /api/paths?field=&limit=&offset=` (public): `Page[PathCard]` of live and coming-soon paths,
  optionally of one field (`field` is a slug, 1..64, else 422; an unknown slug is an empty page).
  `limit` 1..100 (default 20), `offset` 0..10000. Fields: `slug`, `title`, `summary` (`{ar, en}`), `status`, `field {slug, name}`,
  `audience`, `cover_url` (full URL from `media_url`, null when none or invalid), `hours {essentials, practitioner, mastery}`, `owner {slug, name, portrait, photo_url}`,
  `stop_count`, `steps [{topics: [{slug, short_title}]}]`.

## Tables
- `paths`: slug, bilingual title and summary, `status` (`draft`, `coming_soon`, `live`), `audience`,
  `cover_url` (varchar 2048 null: media key or https URL on a media host; an invalid stored value answers null and is logged by path slug), `field_id` (FK `fields`, restrict, indexed), `owner_id` (FK `trainers`, restrict), `hours_*` (owner's estimate per depth),
  `display_order`, timestamps. Index `(status, display_order, slug)`.
- `topics`: stops of a path: `path_id` (FK, cascade), slug, `kind` (`topic`, `fork`, `milestone`), bilingual
  `title` and `short_title`, `step` 1..200, `step_position` 1..20. Unique `(path_id, slug)` and
  `(path_id, step, step_position)`; index `(path_id, kind, step, step_position)`.
- Trainers live in `backend/app/trainers/` (ADR 0005).

## Rules
- Drafts are never listed; live first, then `display_order`, then slug.
- A coming-soon card has null `audience`, `hours` and `owner`, whatever its row holds.
- A live path must have owner, audience and hours (`live_is_complete`); hours grow with depth, 1..2000.
- `photo_url` only through `media_url`; an invalid stored value is returned as null and logged by trainer slug.
- Responses carry no ids, timestamps or `display_order`. Owners load in one extra query (no N+1).
- Seed: web-development, data-analysis (live), mobile-development (coming soon); upserted on slug.
- Stops: only `kind = topic` rows count and are listed; ordered by step then position; topics sharing a step are
  alternatives after a fork. A coming-soon card has `stop_count` 0 and no steps. One query loads the stops of a page.
- Seed adds web (9 topics, 6 steps) and data (5 topics, 4 steps), upserted on `(path, slug)`.
