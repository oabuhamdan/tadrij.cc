# roadmaps (frontend)

The public Roadmaps catalogue (screen P02): one card per live or coming-soon path, with the depth switch choosing the hours shown and field chips (`features/fields`) filtering the cards.
- Field filter: `FieldChips` (All plus each field with `path_count > 0`, from `GET /api/fields`) kept in `?field=<slug>` next to `?depth=` by `useFieldFilter`; an unknown slug means All; `usePathCards(field)` sends `?field=`; a field without visible paths shows "No paths in this field yet" with Show all.

- Route: `/roadmaps` (`SiteLayout`, Roadmaps current, back to Home). Endpoint: `GET /api/paths?limit=&offset=` through `usePathCards` (`useInfiniteQuery`, pages of 20, "Show more paths" loads the next).
- Depth: the shared `DepthSwitch`, kept in the URL as `?depth=essentials|practitioner|mastery` (invalid or missing = Essentials, `depthParam.ts`); visitor try-out only, nothing is saved (note `n_depth`).
- Card (`PathCard`): live shows tag (audience), summary, hours at the depth (Latin digits, i18next plurals), owner `Avatar` and "Open the map" to `roadmapPath(slug)`; coming soon is dashed with "Notify me when it opens" to `/contact` and no numbers. Both links carry the path title in their accessible name.
- Stops (`PathStops`): a live card shows the stop count (`stop_count`, plural labels) and, when `steps` is not empty, a toggle (`aria-expanded`, `aria-controls`) over an `ol` of steps; alternatives on a step are joined with `Intl.ListFormat` disjunction ("React or Node.js"), chips `dir="auto"`. Open state is local per card, closed on load. Coming-soon cards show neither.
- Drawing (`PathCardArt`, `trail.ts`): generated SVG, the `cover_url` image (lazy, decorative) or `--illus-cover-neutral` with the trail when it is null or fails, trail shape chosen from the slug, mirrored in English so it starts at the inline start.
- States: loading skeleton, error with retry, empty, inline error when the next page fails (loaded cards stay).
- Strings: namespace `roadmaps` (EN and AR); depth names from `design-system:depth.*`.
- Journeys: `frontend/e2e/roadmaps.spec.ts`.
