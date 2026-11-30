# admin-fields (frontend)

Admin-managed fields (roadmap item 22, feature `fields`): the dialog on A03 `/admin/paths` and the Field select used by the path dialogs. Backend in `backend/app/fields/`.

- `ManageFieldsDialog` (button "Manage fields" on the admin paths page): lists `GET /api/admin/fields` (`useAdminFields`, key `["admin-fields"]`) with Arabic and English names and counts (paths, drafts, trainers). Each `FieldItem` can move up or down (`useReorderFields` renumbers positions 1..n and sends a `PATCH display_order` only for rows whose position changed), be renamed in place (`NameForm`, `PATCH name`) and be deleted after a second click. Deleting a used field shows the `field_in_use` message with the counts and changes nothing. Adding uses the same `NameForm` (`POST`, slug and last position come from the server).
- `fieldForm.ts`: name checks as the server makes them (1 to 60 characters per language, one line, no control characters) and the list move helper; unit tested.
- `FieldSelect`: the required Field select of `CreatePathDialog` and `PathSettingsDialog`, options from the admin list labelled in the current language; the path's current field stays selectable while the list loads or fails; a failed load shows an alert with retry.
- Every write refreshes `["admin-fields"]`, `["admin-paths"]` (cards show field names) and `["fields"]` (the public list).
- States: loading, empty ("No fields yet") and error with retry. Focus returns to the opener on close (the shared `Modal`). Names are text (`dir="auto"`).
- Strings: namespace `admin-fields` (the `field_in_use` and `field_not_found` messages live here, not in `app:errors`).
- Journeys: `frontend/e2e/admin-fields.spec.ts` (the add, rename and delete journey works on fields it creates and removes them in `finally`; reorder and the path dialogs' writes are answered in the test).
