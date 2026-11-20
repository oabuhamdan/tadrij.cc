# trainers (frontend)

The public Trainers directory (screen P09) and trainer profile (screen P10).

- Route: `/trainers` (`SiteLayout`, Trainers current, back to Home). Endpoint: `GET /api/trainers?specialty=&limit=100` through `useTrainerCards` (query key includes the specialty).
- Filter: `SpecialtyFilter`, a button group with `aria-pressed`; kept in the URL as `?specialty=frontend|backend|data|devops` (`specialtyParam.ts`, anything else means All). Specialty is the stored filter value; expertise tags are free labels and not the filter.
- Card (`TrainerCard`): the whole card links to `/trainers/<slug>`; `Avatar` 72, name, role, expertise tags (`dir="auto"`) and, when the trainer owns live paths, the amber badge "Path owner · <titles>" (titles joined with `Intl.ListFormat`).
- States: loading skeleton, error with retry, empty (no trainer of the specialty) with "Show all".
- Strings: namespace `trainers` (EN and AR).
- Journeys: `frontend/e2e/trainers.spec.ts`.

## Profile (P10)

- Route `/trainers/:slug` (`TrainerProfilePage`), endpoint `GET /api/trainers/{slug}` through `useTrainerProfile`. Back goes to `/trainers`, the crumb is the trainer's name, the tab title is "{{name}} — Trainer profile".
- `TrainerHeader`: 180px portrait, owner badge, h1, "role · N years of experience" (only when set), expertise tags, social links (`https`, new tab, `rel="noopener noreferrer"`).
- `TrainerSections`: owned paths (`OwnedPathCard`, "Open the map" to `/roadmaps/<slug>`), About and Topics (titles of the owned paths' stops). A section without data is not drawn.
- States: loading, error with retry, unknown slug (404) renders the shared `NotFoundPage`.
- Not built yet (deferred in the spec): level chips, course link, upcoming sessions, student count, review date.
- The owner name on the roadmaps path card links here.
