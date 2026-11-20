# trainers

A trainer's public profile: who curates a learning path. It has no account and no email (ADR 0005).
Item 4 (`roadmaps`) added the model and seed it needs; item 10 (`trainers`) extends them.

## Endpoints
- `GET /api/trainers?specialty=&limit=&offset=` (public): `Page[TrainerCard]` ordered by
  `display_order, slug`. `specialty` is `frontend|backend|data|devops` (else 422), `limit` 1..100
  (default 20), `offset` 0..10000.

## Tables
- `trainers`: `slug`, `name_*`, `role_*`, `specialty` (the filter), `portrait` (`p01`..`p12`),
  `photo` (media key or https URL, turned into a URL only through `media_url`), `years_experience`
  (0..60, optional), `bio_*` (both or neither), `display_order`, `created_at`.
- `trainer_expertise`: free tag labels per trainer, unique on `(trainer_id, position 1..10)`.
- `trainer_links`: social links per trainer, `kind` in linkedin/github/x/youtube/website, https only,
  unique on `(trainer_id, kind)`. Read by the profile endpoint (feature `trainer-profile`).

## Rules
- A trainer owns a path only while it is `live`; coming-soon and draft paths show no owner.
- Expertise tags are labels shown on the card, not the filter; the specialty is.
- A stored photo that is not a valid media value gives `photo_url: null` and logs the slug.
- Expertise and owned paths load in one query each per page (no N+1).
- Seed (`seed.py`): the design's six trainers upserted on `slug`, tags on position, links on kind.
