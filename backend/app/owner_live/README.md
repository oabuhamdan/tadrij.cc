# owner_live

Owner side of live training (O05, roadmap item 16): schedule, list, edit and cancel the sessions of
a path, and add, replace or remove the recording of an ended session. Writes go to the
`live_sessions` table of `app.live`; no migration.

## Endpoints (all under `/api/owner/paths/{slug}/live`, guarded by `EditablePathDep`: owner or admin)
- `GET /options`: `{topics: [{slug, title, levels}]}`, `kind = topic` nodes in route order with the
  levels written for them (two queries).
- `GET /sessions?limit=1..50&offset=`: `Page[OwnerLiveSession]`, not-ended sessions first (soonest
  first), then ended (newest first); carries `join_url`, `registrations`, `status`, `recording_url`.
- `POST /sessions` (201): body `OwnerLiveScheduleBody`; the trainer is the path's owner profile.
- `PATCH /sessions/{session_slug}`: only the fields sent change; `topic: null` clears topic and level.
- `DELETE /sessions/{session_slug}` (204): removes the session, prep items and registrations.
- `PUT /sessions/{session_slug}/recording`: body `{recording_url}`; 200 `OwnerLiveSession`.
- `DELETE /sessions/{session_slug}/recording`: 200 `OwnerLiveSession` with `recording_url` null.

## Rules
- The session slug in the URL is looked up inside the path (404 `session_not_found` otherwise);
  no id from the URL or body is used.
- Title 1..120 (trimmed, stored in both languages), duration 5..480, `join_url` at most 2048,
  unknown body fields refused.
- `join_url` passes `validate_user_url`, then its host must belong to the platform: zoom =
  `zoom.us` or `*.zoom.us`; teams = `teams.microsoft.com` or `teams.live.com`.
- `date` and `time` (`HH:MM`) are in the platform zone (`MASAR_TZ`); the start must be after now.
  An edit checks this only when date or time is sent.
- Slug: ASCII words of the title (else `session`) plus the start date, `-2`, `-3` on collision;
  never changes on edit.
- Recording: only after the session ended (`now >= end`, else 409 `session_not_ended`). The link
  passes `validate_user_url` and `live.recordings.embed_url` (YouTube or Vimeo video on a host in
  `MEDIA_ALLOWED_HOSTS`), else 422 `invalid_url` on `recording_url`; the normalized URL is stored.
  Same link again is a no-op; DELETE works any time and repeatedly.
- Editing a topic without sending a level drops the old level.

## Error codes
401/403 access; 404 `path_not_found` (admin) and `session_not_found`; 409 `session_ended`, `session_not_ended`, `slug_conflict` (slug taken by a concurrent
create, 5 retries) and `path_has_no_owner`; 422 `validation_error` plus `level_needs_topic`, `topic_not_found`,
`level_not_available`, `starts_in_past` (field `date`), `invalid_url` and `join_url_host_mismatch`
(field `join_url`). A custom 422 repeats its code as the reason of its field.
