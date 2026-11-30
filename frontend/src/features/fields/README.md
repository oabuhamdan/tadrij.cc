# fields (frontend)

Shared field filter used by Roadmaps, Trainers and onboarding (the admin editing of fields is `admin-fields`).

- `useFields`: `GET /api/fields` (name in both languages, `path_count`).
- `useFieldFilter`: reads `?field=<slug>` (other parameters kept), resolves it against the real fields (unknown means All), offers the chips (fields with `path_count > 0`) and `choose`. `pending` until the list answered; when it fails the page shows everything without chips.
- `FieldChips`: All plus one pressed-state button per field (`aria-pressed`), names in the reader's language; `fieldParam.ts` holds the pure parsing, tested in `fieldParam.test.ts`.
- Strings: namespace `fields` (EN and AR). Journeys: `e2e/roadmaps.spec.ts`, `e2e/trainers.spec.ts`, `e2e/onboarding.spec.ts`.
