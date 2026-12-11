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

## Topic panel (feature `topic-panel`, a summary since item 24)

- Selecting a node writes `?topic=<slug>` (push, so Back closes); `closeTopic` clears it. Old `?topic=` links still open the panel. `?level=` on a map address is ignored: the level is read on the topic page.
- `TopicPanel` loads `GET /api/paths/{slug}/topics/{topic_slug}` (`useTopicDetail`). Title and state chip come from the map node so it opens at once; the body is a skeleton, an error with retry, or `TopicBody`. A topic slug not on the map, or a 404 `topic_not_found`, shows `TopicMissing` and no panel.
- Width 768 px and up: an `aside` beside the map (Escape or Close, focus returns to the node's `data-node` button). Under 768 px (`usePhone`): the shared `Modal` with `size="sheet"` (dialog, focus trap, "Back to the map" first).
- `TopicBody` for a topic shows only the level's one-line goal, "≈ N h" and "Open step" (a link to `/roadmaps/<path>/<topic>?level=<depth>`, built by `topic-page/topicPath.ts`). The level is the prop `depth` (the visitor's `?depth=` try-out, the student's saved target), cut back to the deepest written level; when the page's depth is not written the line says more depth is coming soon and "Open step" opens the deepest written level. The panel has no level or depth switch; depth is chosen only at the top of the page.
- A fork keeps `ForkPanel` (branches = `leads_to`, the student's saved choice) and a milestone its description; both keep the "Comes after"/"Leads to" buttons, which select nodes.
- Below the map a visitor sees `PathMissingArabic` (feature `missing-arabic`): that path's English-only resources by topic, hidden while the section is off, loading or empty.
- A resource with `language === "en"` shows the amber "English only" badge (`EnglishOnlyBadge` of `missing-arabic`), a link to `/missing-arabic`; `ResourceCard` takes `badgeLink` (false in the owner's preview, where it is plain text).
- Resource links pass `safeHttpsUrl` and open with `target="_blank" rel="noopener noreferrer"` (on the topic page, through `LevelView` and `ResourceCard`, which stay here).

## Zoom and pan (feature `map-viewport`)
- `viewport.ts` (pure, Vitest): `{scale, x, y}`; `zoomAround` (0.6 to 1.6, keeps the cursor point fixed), `fit`, `fitWidth`, `centerOn`, `coverView`, `clampPan`, `panIntoView`. `useViewport` turns pointer, wheel and key events into those calls; `touch-action: none` on the box.
- Mouse drag and one-finger drag pan (movement under 5 px stays a click), two pointers pinch, wheel zooms around the cursor without scrolling the page, a quick second tap on a node centres it (`useTouchSelect` delays a touch tap by 320 ms so the double tap can cancel the sheet). Buttons `ZoomControls` (Zoom in, Zoom out, Fit; disabled at the limits). Box focused: arrows pan, `+`/`-` zoom, `0` fits; focusing a node pans it into view. Glides are CSS transitions, off under `prefers-reduced-motion`.
- First load (and path, language, phone change): the "Start here" node centred at scale 1 but never leaving an empty strip (`coverView`), so the first node sits at the reading start (top-right in Arabic); desktop panel open recentres on the selected node. The drawing is always laid out left to right (`dir="ltr"` stage); nodes are placed at mirrored physical x.
- Phone (`usePhone`): `positionsOf(nodes, true)` computes a 400 px vertical zigzag, fit to width; the path header's depth switch moves into `DepthChip` (popover); the hint sits at the bottom so it never covers the "Start here" flag; floating "Start with <first topic>" button.

## Topic page (item 24)
The levels, resources, checklist and community of a topic are also read on the topic page (`topic-page` feature), which reuses `LevelTabs`, `LevelView`, `ResourceCard` and `levelChoice.ts` from here.

## Depth maps (feature depth-maps)
- `depthView.ts` (pure, Vitest): from the one map response, `nodesAtDepth(nodes, depth)` drops topics whose `from_depth` is deeper, bypasses them in `comes_after` and applies that depth's `positions` entry else the base place (mirrors `depth_trail.py`); `pathWithNodes` also fixes `topic_count`. The visitor's map and list follow the try-out depth (`?depth=`, default Essentials) with no request; a topic hidden at that depth shows no panel (it is not "missing").
- Nodes glide to their new place (`MapNode.module.css`), off under `prefers-reduced-motion`; zoom and pan keep their state because the drawing size does not change.
- The student's `/my/roadmap` uses the saved target depth and also drops every node the progress marks `hidden` (`my-roadmap/MyRoadmapPage.tsx`).
