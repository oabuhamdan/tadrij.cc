# admin_users

Admin panel backend (roadmap item 19). This part: the users directory (A02) and role management. Invitations
and the overview are added by later features of the item.

## Endpoints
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

## Tables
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
