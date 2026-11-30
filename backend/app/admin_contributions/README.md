# admin_contributions

Moderation of community contributions (roadmap item 20, spec feature 1 `reports`; design A05).
A learner reports an accepted contribution; an admin hides it, keeps it, or undoes either.

## Endpoints
- `POST /api/community/contributions/{id}/report` body `{reason}` (signed in, CSRF,
  `rate_limit("report")` 5/min per address and 5/min per account): 201 `{status: "reported"}`. `reason` is 5..300 characters after
  trimming, plain text. 404 `contribution_not_found` for an unknown, not accepted, hidden,
  draft-path or own contribution (one code); 409 `already_reported`.
- `GET /api/admin/reports?state=all|open|resolved&limit&offset` (admin): `AdminContribReportPage`,
  open reports first then newest, plus `open` (count of open reports whatever the filter). Items
  carry the reason, state (`open|hidden|kept`), contribution title, author display name, path and
  topic titles and whether it is hidden. Never the reporter, author id or email. Three queries.
- `POST /api/admin/reports/{id}/hide|keep|reopen` (admin, CSRF, `rate_limit("admin-write")`):
  return the updated report; 404 `report_not_found`. Hide and keep act on an open report; repeating the same action
  answers 200 with the current state, the opposite one on a resolved report is 409
  `report_already_resolved` (reopen first). Reopen of an open report changes and logs nothing.
- `POST /api/admin/contributions/{id}/restore` (same policy): `{id, hidden: false}`, idempotent;
  404 `contribution_not_found`.

## Table
`contribution_reports`: `contribution_id`, `reporter_account_id` (unique together, never returned),
`reason`, `created_at`, `resolution` (`hidden|kept|NULL`), `resolved_at`, `resolved_by_account_id`.

## Rules
- Hiding sets `contributions.hidden_at` and resolves every open report of it as `hidden`; reopening
  a hidden report clears it and reopens all `hidden` reports; restore clears it and turns `hidden`
  reports into `kept`. So `hidden` reports exist only while the contribution is hidden.
- Every write locks the contribution row `FOR UPDATE`.
- Logs carry ids only (`contribution.reported`, `admin.report_hidden|kept|reopened`,
  `admin.contribution_restored`).
- Seed (dev and test): two open reports by `muna` and `nour`; nothing hidden.

## Overview (spec feature 3 `contribution-overview`)
- `GET /api/admin/contributions/paths?limit&offset` (admin): one card per `live` path in
  `display_order, slug`: `owner.name`, `accepted`, `pending` (in review and snoozed),
  `avg_review_days` (one decimal, mean of `decided_at - submitted_at` over accepted, declined and
  duplicate), `acceptance_percent` (accepted over those three, half rounded up), and
  `waiting_over_5_days` (in review, `COALESCE(resubmitted_at, submitted_at)` strictly more than 5
  days old on the app clock; snoozed never waits). Null average and percent with nothing decided.
  Hidden rows count in nothing. Two statements.
- `GET /api/admin/contributions?status=all|in_review|accepted|not_accepted|hidden&path=<slug>&limit&offset`
  (admin): newest first by `COALESCE(decided_at, submitted_at)`, `id`. `state` is `hidden` when
  hidden, else `in_review` (also snoozed), `accepted`, `changes_requested`, `not_accepted`
  (declined, duplicate). `all` and `hidden` include hidden rows; the other filters exclude them.
  Unknown `path` slug gives an empty page, a malformed one 422. No link, reason, note or email.
- Modules: `overview_cards.py`, `overview_table.py`. No new table or migration.
