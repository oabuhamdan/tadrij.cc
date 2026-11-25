# onboarding

Onboarding (roadmap item 6). The saved target depth per account and path, and the three first-run questions.

## Endpoints (signed-in account; the account is only ever the session's)
- `GET /api/me/paths/{slug}/target`: `{"depth": "essentials"|"practitioner"|"mastery"|null}` (null when none saved).
- `PUT /api/me/paths/{slug}/target` body `{"depth": ...}` (required, closed enum, extra keys refused): upserts, answers the same shape. Needs the CSRF token.
- 401 `not_signed_in`; 403 `csrf_failed` on the PUT; 404 `path_not_found` (one body) for a malformed slug (not 1..64 chars of the slug pattern), an unknown, draft or coming-soon path; 422 `validation_error` with `fields.depth` = `missing` or `invalid_choice`.

## Questions (signed-in account, CSRF on the PUT)
- `PUT /api/onboarding` body `{goal?, experience?, depth?, path?}` (all optional, closed enums, `path` a slug of 1..64 chars, extra keys refused). `depth` null = skipped = Essentials. Answers `{depth, suggestion: {slug, title: {ar, en}, matched} | null}`. One transaction: upsert the answers, pick the suggested path, upsert its target.
- `GET /api/onboarding`: `{completed, goal, experience, depth (null when skipped), skipped, path}`; all null before the first save.
- Suggested path (`service.suggest_path`, note `n_S01`): a carried live slug; the goal's live path (`GOAL_PATHS`: web, data); the first live path by `(display_order, slug)` for unsure or no goal; the first live path with `matched = false` for mobile, ui, cloud. A stale or coming-soon carried slug is ignored. No live path: `suggestion` null, answers still saved, no target. A later save or skip overwrites an existing target for the suggested path, with Essentials when the depth question was skipped (as the spec says).
- Errors: 401, 403 `csrf_failed`, 422 `validation_error` (`invalid_choice` for enums; `invalid_format`, `too_long`, `too_short` for `path`). Log: `onboarding.saved account_id skipped matched`.

## Tables
- `path_target`: PK `(account_id, path_id)`, cascades from `account` and `paths`, `depth` 1..3 (1 Essentials), `updated_at`; index on `path_id`.
- `onboarding_answer`: one row per account (goal, experience, effective depth, skipped, suggested path).

## Module interface (no HTTP)
`targets.get_target(session, account_id, path_id) -> Depth | None`, `targets.save_target(session, account_id, path_id, depth)` (upsert, last write wins), `schemas.Depth` (`number`, `from_number`), `service.live_path_by_slug`. Item 7 imports these; it adds no second target table.
