# features

One folder per feature (CLAUDE.md "Parallel work"). The shell discovers these files on its own; never edit a central list:

- `routes.tsx`: `export const routes: RouteObject[]`, paths relative to `/` (`"roadmaps"`, `"roadmaps/:slug"`). A path claimed by two features fails at startup and in `src/app/featureRoutes.test.ts`. A feature route for `/` (`{ index: true }`) replaces the placeholder home.
- `strings.en.json` and `strings.ar.json`: the feature's namespace (the folder name); use `t("<feature>:<key>")`. Both files carry the same keys (`src/i18n/strings.test.ts`).
- `README.md`: what the feature does, its routes and endpoints, the rules it enforces.

Data hooks call `api` from `src/api/client.ts`; time comes from `src/clock/`.
- Public pages render inside `SiteLayout` and link only to addresses in `src/app/shell/sitePaths.ts` (see `src/app/shell/README.md`).
