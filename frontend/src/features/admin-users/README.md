# admin-users (frontend)

The admin panel's Users and roles screen (A02), as the people directory.

- Route: `/admin/users` (`PanelLayout panel="admin" active="users"`, back to `/admin`). The shell's guard shows "Sign in to open your panel" to a visitor and "You do not have this panel" to anyone without the admin panel; the page body (and its request) only renders for an admin.
- Endpoint: `GET /api/admin/users?q=&role=&limit=&offset=` through `useAdminUsers` (`useInfiniteQuery`, pages of 20, key `["admin-users", q, role]`, previous list kept while a new search loads).
- Address state: search in `?q=` (typed text applied after 300 ms), role in `?role=` (`student|trainer|owner|admin`; anything else is `all`). Reloading keeps both.
- Components: `UsersPage` (states), `UsersToolbar` (search and `aria-pressed` role pills, counts from the API, stable whatever the search), `UsersTable` (real table, `scope`, scrolls sideways under 700px, join month and year through the app clock zone), `RoleTags`.
- States: loading skeleton, error with retry, empty ("No one matches" with Clear filters), inline error when the next page fails, "Show more" only while more rows exist.
- "Edit roles" (`RoleEditModal`, `useSetRoles`, pure `roleEdit.ts`): `PUT /api/admin/users/{id}/roles` with `{trainer, admin}`; shared `Modal`; guard errors (`cannot_remove_own_admin`, `last_admin`, `owns_paths`, `user_not_found`) map by code to `roles.error.*`, other errors to `app:errors.*`; success closes, toasts "Roles updated" and refetches the lists (rows and counts). The own Admin box is locked from the row's server-set `is_self`; the server still enforces the rule. "Invite a trainer" is added by the trainer-invitations ticket.
- Strings: namespace `admin-users` (`users.*`). Journeys: `frontend/e2e/admin-users.spec.ts`.
