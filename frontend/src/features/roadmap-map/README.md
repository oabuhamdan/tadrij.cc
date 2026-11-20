# roadmap-map (frontend)

The visitor's map of one live path (screen P03; phone M02). Feature `path-map`: header, links, depth try-out, map and list. The topic panel (feature `topic-panel`) and zoom and pan (`map-viewport`) are added later.

- Route: `/roadmaps/:slug` (`routes.tsx`, lazy `RoadmapMapPage`, `SiteLayout` with Roadmaps current, back to `/roadmaps`, crumb = path title). Endpoint: `GET /api/paths/{slug}/map` through `useRoadmapMap`; `404 path_not_found` shows the "not open yet or does not exist" page, other failures an error with retry; no nodes shows an empty state.
- Address: `?depth=essentials|practitioner|mastery` (try-out only, `roadmaps/depthParam.ts`, nothing is saved), `?view=list`, `?topic=<slug>` (pushes history; an unknown slug is ignored). One hook, `useMapParams`.
- Header: title, summary, topic count, owner (`Avatar`, "From the curation of", last review printed in UTC by `reviewDate.ts`), path links in new tabs with `rel="noopener noreferrer"` (kind colours are tokens `--color-link-*`).
- Depth try-out: shared `DepthSwitch` plus the path's hours per depth. `SignUpBanner` (to sign-up with `?next` here) is hidden for a signed-in viewer.
- Map: nodes at stored coordinates measured from the inline-start edge (`layout.ts`, else a computed layout), edges between "comes after" nodes (`edges.ts`, mirrored by direction), ring per `available_levels` (`NodeRing`), sign per visitor state (`nodeState.ts`: first topic available with the "Start here" flag, others locked, fork diamond, milestone flag). Each node is a button named "<title> — <state>". `NodeList` is the same nodes in route order (`depthText.ts`).
- Strings: namespace `roadmap-map` (EN and AR).
- Journeys: `frontend/e2e/roadmap-map.spec.ts`; pure logic in the `*.test.ts` files.
