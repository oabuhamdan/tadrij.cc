# roadmaps

The public catalogue of learning paths (P02). Item 5 (`roadmap-map`) and later items build on `paths`.

## Endpoint
- `GET /api/paths?limit=&offset=` (public): `Page[PathCard]` of live and coming-soon paths. `limit` 1..100
  (default 20), `offset` 0..10000. Fields: `slug`, `title`, `summary` (`{ar, en}`), `status`, `audience`,
  `cover_kind`, `hours {essentials, practitioner, mastery}`, `owner {slug, name, portrait, photo_url}`.

## Tables
- `paths`: slug, bilingual title and summary, `status` (`draft`, `coming_soon`, `live`), `audience`,
  `cover_kind`, `owner_id` (FK `trainers`, restrict), `hours_*` (owner's estimate per depth),
  `display_order`, timestamps. Index `(status, display_order, slug)`.
- Trainers live in `backend/app/trainers/` (ADR 0005).

## Rules
- Drafts are never listed; live first, then `display_order`, then slug.
- A coming-soon card has null `audience`, `hours` and `owner`, whatever its row holds.
- A live path must have owner, audience and hours (`live_is_complete`); hours grow with depth, 1..2000.
- `photo_url` only through `media_url`; an invalid stored value is returned as null and logged by trainer slug.
- Responses carry no ids, timestamps or `display_order`. Owners load in one extra query (no N+1).
- Seed: web-development, data-analysis (live), mobile-development (coming soon); upserted on slug.
