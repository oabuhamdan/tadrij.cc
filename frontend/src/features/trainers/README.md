# trainers (frontend)

The public Trainers directory (screen P09) and trainer profile (screen P10).

- Route: `/trainers` (`SiteLayout`, Trainers current, back to Home). Endpoint: `GET /api/trainers?field=&limit=100` through `useTrainerCards` (query key includes the field; it waits for the field list).
- Filter: the shared `FieldChips` of `features/fields` (button group with `aria-pressed`: All plus each field with paths), kept in the URL as `?field=<slug>` through `useFieldFilter`; an unknown slug means All and `?specialty=` is no longer read. Expertise tags are free labels and not the filter.
- Card (`TrainerCard`): the whole card links to `/trainers/<slug>`; `Avatar` 72, name, role, expertise tags (`dir="auto"`) and, when the trainer owns live paths, the amber badge "Path owner · <titles>" (titles joined with `Intl.ListFormat`).
- States: loading skeleton, error with retry, empty (no trainer in the field) with "Show all".
- Strings: namespace `trainers` (EN and AR).
- Journeys: `frontend/e2e/trainers.spec.ts`.

## Profile (P10)

- Route `/trainers/:slug` (`TrainerProfilePage`), endpoint `GET /api/trainers/{slug}` through `useTrainerProfile`. Back goes to `/trainers`, the crumb is the trainer's name, the tab title is "{{name}} — Trainer profile".
- `TrainerHeader`: 180px portrait, owner badge, h1, "role · N years of experience" (only when set), expertise tags, social links (`https`, new tab, `rel="noopener noreferrer"`).
- `TrainerSections`: owned paths (`OwnedPathCard`, "Open the map" to `/roadmaps/<slug>`), About and Topics (the first six stop titles of the owned paths, then "and N more"; the map has them all). A section without data is not drawn.
- States: loading, error with retry, unknown slug (404) renders the shared `NotFoundPage`.
- Not built yet (deferred in the spec): level chips, course link, upcoming sessions, student count, review date.
- The owner name on the roadmaps path card links here.
