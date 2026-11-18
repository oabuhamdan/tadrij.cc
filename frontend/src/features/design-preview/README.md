# design-preview

A page showing every shared design-system component in both languages, so components can be seen and tested before screens use them. Built only when `VITE_DESIGN_PREVIEW=1` (`make dev`, `make e2e`); the production image and `make check-frontend`'s `vite build` leave it out, and `routes.test.ts` proves the routes are empty without the flag.

- Routes: `/design-system` (palette, type, buttons, tags, cards, field, alerts, toasts, dialog, loading/empty/error states with a counting retry), `/design-system/crash` (throws while rendering, for the router error page journey).
- No endpoints, no tables. Copy in `strings.{en,ar}.json` (namespace `design-preview`).
- Journeys: `frontend/e2e/design-system.spec.ts`.
