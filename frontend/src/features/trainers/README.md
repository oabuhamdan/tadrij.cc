# trainers (frontend)

The public Trainers directory (screen P09). The profile page (P10) is added by the trainer-profile feature.

- Route: `/trainers` (`SiteLayout`, Trainers current, back to Home). Endpoint: `GET /api/trainers?specialty=&limit=100` through `useTrainerCards` (query key includes the specialty).
- Filter: `SpecialtyFilter`, a button group with `aria-pressed`; kept in the URL as `?specialty=frontend|backend|data|devops` (`specialtyParam.ts`, anything else means All). Specialty is the stored filter value; expertise tags are free labels and not the filter.
- Card (`TrainerCard`): the whole card links to `/trainers/<slug>`; `Avatar` 72, name, role, expertise tags (`dir="auto"`) and, when the trainer owns live paths, the amber badge "Path owner · <titles>" (titles joined with `Intl.ListFormat`).
- States: loading skeleton, error with retry, empty (no trainer of the specialty) with "Show all".
- Strings: namespace `trainers` (EN and AR).
- Journeys: `frontend/e2e/trainers.spec.ts`.
