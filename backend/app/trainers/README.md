# trainers

A trainer's public profile: who curates a learning path. It has no account and no email (ADR 0005).
Item 4 (`roadmaps`) added the model and seed it needs; item 10 (`trainers`) extends them.

## Endpoints
- `GET /api/trainers?field=&limit=&offset=` (public): `Page[TrainerCard]` ordered by
  `display_order, slug`. `field` is a field slug (1..64, else 422; an unknown slug is an empty page),
  `limit` 1..100 (default 20), `offset` 0..10000. Card and profile carry `field {slug, name}`.

- `GET /api/trainers/{slug}` (public): `TrainerProfile` = card fields plus `years_experience`, `bio`,
  `links` (kind order) and `owned_paths` (live only: slug, title, summary, `topic_count`, topic
  titles in route order). Unknown or malformed slug: 404 `trainer_not_found`. Code in
  `profile_service.py`; fixed 5 queries however many paths.

## Tables
- `trainers`: `slug`, `name_*`, `role_*`, `field_id` (FK `fields`, restrict, indexed; the filter), `portrait` (`p01`..`p12`),
  `photo` (media key or https URL, turned into a URL only through `media_url`), `years_experience`
  (0..60, optional), `bio_*` (both or neither), `display_order`, `created_at`.
- `trainer_expertise`: free tag labels per trainer, unique on `(trainer_id, position 1..10)`.
- `trainer_links`: social links per trainer, `kind` in linkedin/github/x/youtube/website, https only,
  unique on `(trainer_id, kind)`. Read by the profile endpoint (feature `trainer-profile`).

## Rules
- A trainer owns a path only while it is `live`; coming-soon and draft paths show no owner.
- Expertise tags are labels shown on the card, not the filter; the field is.
- A stored photo that is not a valid media value gives `photo_url: null` and logs the slug.
- Expertise and owned paths load in one query each per page (no N+1).
- Seed (`seed.py`): the design's six trainers upserted on `slug`, tags on position, links on kind.
- Profile links are re-checked with `validate_user_url` on read; a bad stored value is dropped and
  logged by trainer slug. Only `kind = topic` stops are listed under an owned path.
- A link `kind` is not tied to its host (a `github` link may point anywhere on https); check this when
  link writes arrive.
