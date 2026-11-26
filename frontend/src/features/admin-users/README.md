# admin-users (frontend)

The admin panel's Users and roles screen (A02), as the people directory.

- Route: `/admin/users` (`PanelLayout panel="admin" active="users"`, back to `/admin`). The shell's guard shows "Sign in to open your panel" to a visitor and "You do not have this panel" to anyone without the admin panel; the page body (and its request) only renders for an admin.
- Endpoint: `GET /api/admin/users?q=&role=&limit=&offset=` through `useAdminUsers` (`useInfiniteQuery`, pages of 20, key `["admin-users", q, role]`, previous list kept while a new search loads).
- Address state: search in `?q=` (typed text applied after 300 ms), role in `?role=` (`student|trainer|owner|admin`; anything else is `all`). Reloading keeps both.
- Components: `UsersPage` (states), `UsersToolbar` (search and `aria-pressed` role pills, counts from the API, stable whatever the search), `UsersTable` (real table, `scope`, scrolls sideways under 700px, join month and year through the app clock zone), `RoleTags`.
- States: loading skeleton, error with retry, empty ("No one matches" with Clear filters), inline error when the next page fails, "Show more" only while more rows exist.
- "Edit roles" (`RoleEditModal`, `useSetRoles`, pure `roleEdit.ts`): `PUT /api/admin/users/{id}/roles` with `{trainer, admin}`; shared `Modal`; guard errors (`cannot_remove_own_admin`, `last_admin`, `owns_paths`, `user_not_found`) map by code to `roles.error.*`, other errors to `app:errors.*`; success closes, toasts "Roles updated" and refetches the lists (rows and counts). The own Admin box is locked from the row's server-set `is_self`; the server still enforces the rule.
- Strings: namespace `admin-users` (`users.*`). Journeys: `frontend/e2e/admin-users.spec.ts`.

## Trainer invitations (A02 dialog and `/invite/:token`)
- "+ Invite a trainer" on `/admin/users` opens `InviteTrainerModal`: email (`dir="ltr"`, checked in the browser by `inviteEmail.ts` before any request), optional profile select (`GET /api/admin/trainer-profiles` through `useTrainerProfileOptions`; on failure only the select is disabled, with a retry), `POST /api/admin/trainer-invitations` through `useInviteTrainer`. Server reasons (`already_trainer`, `trainer_profile_taken`, `mail_unavailable`, `trainer_not_found`) show as an inline alert, email field errors under the field; success closes and toasts "Invitation sent to <email>".
- `/invite/:token` (`AcceptInvitationPage`, public layout): a visitor gets Sign in and Sign up with `?next=/invite/<token>`; a signed-in person gets Accept (`POST /api/trainer-invitations/accept`, the token only in the body, `useAcceptInvitation`), then the success, not-found, expired (410) or wrong-account (403, with Sign out) state. `useNoReferrer` sets `<meta name="referrer" content="no-referrer">` while the page is mounted.
- Note: after sign-up the auth page returns to this page because `next` is an `/invite/<token>` path (auth's `signUpArrival`); every other sign-up still lands on onboarding.
- Journeys: `frontend/e2e/trainer-invitations.spec.ts` (the accept journey spends the seeded token and adds an account, so it runs in English only and sorts after the specs that count accounts).

## Control panel statistics (A01, `/admin`)
- Route `/admin` (`OverviewPage`, `PanelLayout panel="admin" active="overview"`, back to Site, badge on the Content item from `attention.courses_in_review`). The request waits for the viewer to be an admin, so a visitor or student sees only the panel guard and makes no `/api/admin/overview` call.
- Endpoint: `GET /api/admin/overview?days=7|30|90` through `useOverview` (key `["admin-overview", days]`, previous numbers kept while a period loads). Period in `?days=` (default 30, anything else is 30).
- Components: `OverviewHeader` (greeting from `greeting.ts` and the app clock, `aria-pressed` period buttons), `KpiCards` (list of four labelled values, `useCountUp`, `deltaLabel.ts` chips, red when negative, hidden for `null`), `DailyChart` (`overviewChart.ts`, `role="img"` naming the first and last values, legend, "Today" bubble), `PeopleBars`, `PathHealth` (real table; scrolls inside its card), `DecisionCard` (courses row to `/admin/content` or "Nothing needs your decision"), `OverviewSkeleton`.
- States: skeleton cards while loading, error with retry, an all-zero window draws zeros and flat lines, no paths shows "No paths yet". Reduced motion switches off the draw, grow, fade and ping animations.
- Strings: namespace `admin-users` (`overview.*`). The greeting uses the first word of the account's display name as stored (the seeded admin's is Arabic in both languages). Journeys: `frontend/e2e/admin-overview.spec.ts`.
