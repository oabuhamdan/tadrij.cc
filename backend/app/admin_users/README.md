# admin_users

Admin panel backend (roadmap item 19). This part: the users directory (A02). Roles, invitations
and the overview are added by later features of the item.

## Endpoints
- `GET /api/admin/users?q=&role=&limit=&offset=` (admin only: 401 `not_signed_in`, 403 `forbidden`):
  `UserPage` = `Page[AdminUser]` plus `counts {all, student, trainer, owner, admin}`. `q` is
  stripped, at most 80 characters, matched as a case-insensitive substring of name or email
  (`%`, `_`, `\` are literal); `role` is `all|student|trainer|owner|admin` (else 422); order is
  `created_at` desc, `id` desc. Fixed query count: page, total, counts, owned paths.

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
