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
