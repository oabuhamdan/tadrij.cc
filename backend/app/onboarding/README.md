# onboarding

Onboarding (roadmap item 6). This part: the saved target depth per account and path.

## Endpoints (signed-in account; the account is only ever the session's)
- `GET /api/me/paths/{slug}/target`: `{"depth": "essentials"|"practitioner"|"mastery"|null}` (null when none saved).
- `PUT /api/me/paths/{slug}/target` body `{"depth": ...}` (required, closed enum, extra keys refused): upserts, answers the same shape. Needs the CSRF token.
- 401 `not_signed_in`; 403 `csrf_failed` on the PUT; 404 `path_not_found` (one body) for a malformed slug (not 1..64 chars of the slug pattern), an unknown, draft or coming-soon path; 422 `validation_error` with `fields.depth` = `missing` or `invalid_choice`.

## Tables
- `path_target`: PK `(account_id, path_id)`, cascades from `account` and `paths`, `depth` 1..3 (1 Essentials), `updated_at`; index on `path_id`.
- `onboarding_answer`: one row per account (goal, experience, effective depth, skipped, suggested path); filled by the questions feature.

## Module interface (no HTTP)
`targets.get_target(session, account_id, path_id) -> Depth | None`, `targets.save_target(session, account_id, path_id, depth)` (upsert, last write wins), `schemas.Depth` (`number`, `from_number`), `service.live_path_by_slug`. Item 7 imports these; it adds no second target table.
