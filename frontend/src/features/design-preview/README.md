# design-preview

A page showing every shared design-system component in both languages, so components can be seen and tested before screens use them. Built only when `VITE_DESIGN_PREVIEW=1` (`make dev`, `make e2e`); the production image and `make check-frontend`'s `vite build` leave it out, and `routes.test.ts` proves the routes are empty without the flag.

- Routes: `/design-system` (inside `SiteLayout`, back bar to Home; palette, type, buttons, tags, cards, field, alerts, toasts, dialog, loading/empty/error states with a counting retry, the twelve portraits, photos and their fallbacks, an avatar stack, the ten covers and a cover photo, the depth switch, stat tiles; the dialog raises a toast inside itself), `/design-system/site/:section` (a sample public page with that navbar section current: `roadmaps`, `courses`, `live`, `calendar`, `trainers`, `contact`; others show not found), `/design-system/crash` (throws while rendering, for the router error page journey).
- No endpoints, no tables. Copy in `strings.{en,ar}.json` (namespace `design-preview`), loaded only when the flag is on (`src/i18n/resources.ts`). Sample photo and cover URLs are on the default media host (`SAMPLE_MEDIA` in `DisplaySections.tsx`); e2e answers them locally.
- Journeys: `frontend/e2e/design-system.spec.ts`, `frontend/e2e/display-components.spec.ts`, `frontend/e2e/site-shell.spec.ts`.
