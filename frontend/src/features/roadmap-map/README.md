# roadmap-map (frontend)

The visitor's map of one live path (screen P03; phone M02). Feature `path-map`: header, links, depth try-out, map and list. The topic panel (feature `topic-panel`) and zoom and pan (`map-viewport`) are added later.

- `PathAbout`: on a phone the summary, community links, owner card and sign-up banner sit below the map; the header is only title and owner line (M02).
- Route: `/roadmaps/:slug` (`routes.tsx`, lazy `RoadmapMapPage`, `SiteLayout` with Roadmaps current, back to `/roadmaps`, crumb = path title). Endpoint: `GET /api/paths/{slug}/map` through `useRoadmapMap`; `404 path_not_found` shows the "not open yet or does not exist" page, other failures an error with retry; no nodes shows an empty state.
- Address: `?depth=essentials|practitioner|mastery` (try-out only, `roadmaps/depthParam.ts`, nothing is saved), `?view=list`, `?topic=<slug>` (pushes history; an unknown slug is ignored). One hook, `useMapParams`.
- Header: title, summary, topic count, owner (`Avatar`, "From the curation of", last review printed in UTC by `reviewDate.ts`), path links in new tabs with `rel="noopener noreferrer"` (kind colours are tokens `--color-link-*`).
- Depth try-out: shared `DepthSwitch` plus the path's hours per depth. `SignUpBanner` (to sign-up with `?next` here) is hidden for a signed-in viewer.
- Map: nodes at stored coordinates measured from the inline-start edge (`layout.ts`, else a computed layout), edges between "comes after" nodes (`edges.ts`, mirrored by direction), ring per `available_levels` (`NodeRing`), sign per visitor state (`nodeState.ts`: first topic available with the "Start here" flag, others locked, fork diamond, milestone flag). Each node is a button named "<title> — <state>". `NodeList` is the same nodes in route order (`depthText.ts`).
- Strings: namespace `roadmap-map` (EN and AR).
- Journeys: `frontend/e2e/roadmap-map.spec.ts`; pure logic in the `*.test.ts` files.

## Topic panel (feature `topic-panel`)

- Selecting a node writes `?topic=<slug>` (push, so Back closes); `?level=<depth>` is the open level tab (replace). `closeTopic` clears both.
- `TopicPanel` loads `GET /api/paths/{slug}/topics/{topic_slug}` (`useTopicDetail`). Title and state chip come from the map node so it opens at once; the body is a skeleton, an error with retry, or `TopicBody`. A topic slug not on the map, or a 404 `topic_not_found`, shows `TopicMissing` and no panel.
- Width 768 px and up: an `aside` beside the map (Escape or Close, focus returns to the node's `data-node` button). Under 768 px (`usePhone`): the shared `Modal` with `size="sheet"` (dialog, focus trap, "Back to the map" first).
- `TopicBody`: description, "Comes after"/"Leads to" buttons, locked note (a visitor sees every topic but the first as locked; still browsable), then the fork (`ForkPanel`: branches = `leads_to`), the milestone (description only) or the levels (`LevelTabs`, `LevelView`, `ResourceCard`), the visitor sign-up prompt (hidden when signed in) and the owner row. `children` of `TopicPanel` is a render function called with `{ depth }` (the open level, null for fork or milestone): the extension area for item 13 ("From the community").
- Level choice (`levelChoice.ts`): `?level=` wins, else the try-out depth cut back to the levels written; depths not written are "Coming soon" tabs with a dashed note.
- Resource links pass `safeHttpsUrl` and open with `target="_blank" rel="noopener noreferrer"`; a resource without a valid url draws no link; a project's action only expands its details.

## Zoom and pan (feature `map-viewport`)
- `viewport.ts` (pure, Vitest): `{scale, x, y}`; `zoomAround` (0.6 to 1.6, keeps the cursor point fixed), `fit`, `fitWidth`, `centerOn`, `coverView`, `clampPan`, `panIntoView`. `useViewport` turns pointer, wheel and key events into those calls; `touch-action: none` on the box.
- Mouse drag and one-finger drag pan (movement under 5 px stays a click), two pointers pinch, wheel zooms around the cursor without scrolling the page, a quick second tap on a node centres it (`useTouchSelect` delays a touch tap by 320 ms so the double tap can cancel the sheet). Buttons `ZoomControls` (Zoom in, Zoom out, Fit; disabled at the limits). Box focused: arrows pan, `+`/`-` zoom, `0` fits; focusing a node pans it into view. Glides are CSS transitions, off under `prefers-reduced-motion`.
- First load (and path, language, phone change): the "Start here" node centred at scale 1 but never leaving an empty strip (`coverView`), so the first node sits at the reading start (top-right in Arabic); desktop panel open recentres on the selected node. The drawing is always laid out left to right (`dir="ltr"` stage); nodes are placed at mirrored physical x.
- Phone (`usePhone`): `positionsOf(nodes, true)` computes a 400 px vertical zigzag, fit to width; the path header's depth switch moves into `DepthChip` (popover); the hint sits at the bottom so it never covers the "Start here" flag; floating "Start with <first topic>" button.

## Topic page (item 24)
The levels, resources, checklist and community of a topic are also read on the topic page (`topic-page` feature), which reuses `LevelTabs`, `LevelView`, `ResourceCard`, `VisitorPrompt` and `OwnerRow` (exported from `TopicBody.tsx`).
