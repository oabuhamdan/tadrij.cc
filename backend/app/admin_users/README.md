# admin_users

Admin panel backend (roadmap item 19). This part: the users directory (A02), role management and trainer invitations. The overview
statistics (A01) are in `overview_service.py`.

## Endpoints
- `GET /api/admin/overview?days=7|30|90` (admin only, default 30, else 422): `Overview` with `kpis`
  (`accounts`, `joined`, `courses_tracked`, `lessons_finished`, each `{value, change,
  change_is_percent, series}`), `daily`, `people`, `paths` (at most 20, `display_order, slug`) and
  `attention.courses_in_review`. Days are Amman calendar days, the window ends today inclusive;
  `change` is the integer percent against the previous `days` days (null when that had 0), except
  accounts, whose `change` is the number joined in the window. Seven selects whatever the data;
  no account names or emails (owners are trainer-profile names).
- `GET /api/admin/users?q=&role=&limit=&offset=` (admin only: 401 `not_signed_in`, 403 `forbidden`):
  `UserPage` = `Page[AdminUser]` plus `counts {all, student, trainer, owner, admin}`. `q` is
  stripped, at most 80 characters, matched as a case-insensitive substring of name or email
  (`%`, `_`, `\` are literal); `role` is `all|student|trainer|owner|admin` (else 422); order is
  `created_at` desc, `id` desc. Fixed query count: page, total, counts, owned paths.
  Each row carries `is_self`, true only for the caller's own account (the dialog uses it to lock the own Admin box).
- `PUT /api/admin/users/{id}/roles` body `{trainer, admin}` (both booleans, no other field; admin
  only, CSRF, `rate_limit("admin-write")`): sets the stored roles to exactly the body and returns
  the `AdminUser`. 404 `user_not_found`; 409 `cannot_remove_own_admin`, `last_admin`,
  `owns_paths`; 422 for id outside 1..2^63-1 or a bad body. Logs
  `admin.roles_changed actor= target= granted= revoked=` (ids only).

- `POST /api/admin/trainer-invitations` body `{email, trainer_slug?}` (admin, CSRF,
  `rate_limit("admin-invite")` 10/min): replaces the email's pending invitation, mails
  `{PUBLIC_BASE_URL}/invite/<token>` (English and Arabic, expiry date) and returns 201
  `{email, expires_at, trainer}`, never the token. 404 `trainer_not_found`; 409
  `already_trainer`, `trainer_profile_taken`; 503 `mail_unavailable` (nothing stored).
- `GET /api/admin/trainer-profiles?limit&offset` (admin): `Page[{slug, name}]` of profiles no
  account runs yet, for the invite form's select.
- `POST /api/trainer-invitations/accept` body `{token}` (any signed-in account, CSRF,
  `rate_limit("invite-accept")` 10/min): grants `trainer`, links the named profile if still free,
  returns `{status, profile_linked}`. 404 `invitation_not_found` (unknown or already used, one
  code), 410 `invitation_expired` (at `expires_at` exactly), 403 `invitation_wrong_account`
  (the account email must equal the invited one; never returned). Logs
  `admin.invitation_sent`, `admin.invitation_accepted` with ids only.

## Tables
- `trainer_invitation` (second migration): `email` (lower case), `token_hash` (SHA-256 hex,
  unique), optional `trainer_id`, `invited_by`, `created_at`, `expires_at` (+14 days on the app
  clock), `accepted_at`; partial unique index on `email` where not accepted.
- `trainers.user_id` (this item's migration): nullable unique FK to `account.id`, ON DELETE SET NULL;
  links a trainer profile to the account that runs it. Never in a public response.
- Indexes added for the admin pages: `account.created_at`, `course_enrollments.tracked_at`,
  `lesson_completions.finished_at`.

## Rules
- Roles shown: `admin` and `trainer` when stored, `owner` when derived (account -> trainer profile
  -> path owner), `student` only when none of those (ADR 0006). The Students pill and its count
  mean plain learners; counts cover all accounts, not narrowed by search or role.
- Email appears only in these admin responses; no password hash or session data ever.
- A substring search is a sequential scan, fine at the scale of the 10,000 offset cap.
- Seed (`seed.py`, dev and test only): the design's seven people with join dates, trainer
  profiles linked to accounts; production seeds nothing.
- Role guards (`roles_service.set_roles`): revoking admin first locks every `admin` grant in id
  order (`FOR UPDATE`), so concurrent revocations queue and the later one sees the earlier
  result; then own-admin, last-admin and a demoted actor are refused. Removing `trainer` from
  an account whose linked profile owns a path is 409 `owns_paths`; the profile link stays.
  Roles load per request, so changes apply on the target's next request.
- Invitations (ADR 0007): the token is 32 random bytes (`secrets`), only its hash is stored and
  it is looked up by hash then compared in constant time; accepting locks the row (`FOR UPDATE`),
  so racing accepts leave one; inviting takes an advisory lock per email, so one pending row
  stays. The mail is sent before the commit: a delivery failure rolls the row back. Settings:
  `PUBLIC_BASE_URL` (production: https, not localhost or `.example`) and `DEMO_INVITATION_TOKEN`
  (seeds the pending invitation for `invitee@tadrij.example`; production refuses any value).
