# my-roadmap (frontend)

The student's page `/my/roadmap` (screen S03) inside the student panel (`PanelLayout`, "My roadmap" active, back to the dashboard, crumb "My roadmap: <path title>"). A visitor gets the panel guard's sign-in prompt.

- Which path: `?path=<slug>`, else `GET /api/me/roadmap` (`useCurrentPath`). An unknown or unlisted slug, or no live path, shows the empty state with a link to Roadmaps; failures show an error with retry (`useMyRoadmap` folds loading, error, empty and ready).
- Data: the shared map (`useRoadmapMap`) and `GET /api/me/paths/{slug}/progress` (`useProgress`, key `["my-progress", slug]`). `studentMaps.ts` turns the server's node states and completed depths into what `MapView`/`NodeList` draw; the server alone decides states, percent and Continue.
- Target depth: the shared `DepthTryOut` switch, saved by `useSaveTarget` (`PUT /api/me/paths/{slug}/target`): the cached progress moves at once, the response is refetched (percent and Continue), a failure rolls the switch back and shows the error toast. Rings never depend on the target.
- `ProgressBar` (`role="progressbar"`, "toward <depth>"), `ContinueButton` (opens the next topic at its level, or the fork; "finished" note with an offer to aim deeper when `next` is null).
- Map and list are item 5's, with optional props: `nodeStates`, `completedDepths` (amber ring arcs, check badge on done nodes, no "Start here" flag for students).
- Strings: namespace `my-roadmap` (EN and AR). Journeys: `frontend/e2e/my-roadmap.spec.ts`.
- Completing levels, undo and the fork choice are the `unlocking` ticket (04).
