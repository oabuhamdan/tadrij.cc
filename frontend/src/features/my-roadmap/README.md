# my-roadmap (frontend)

The student's page `/my/roadmap` (screen S03) inside the student panel (`PanelLayout`, "My roadmap" active, back to the dashboard, crumb "My roadmap: <path title>"). A visitor gets the panel guard's sign-in prompt.

- Which path: `?path=<slug>`, else `GET /api/me/roadmap` (`useCurrentPath`). An unknown or unlisted slug, or no live path, shows the empty state with a link to Roadmaps; failures show an error with retry (`useMyRoadmap` folds loading, error, empty and ready).
- Data: the shared map (`useRoadmapMap`) and `GET /api/me/paths/{slug}/progress` (`useProgress`, key `["my-progress", slug]`). `studentMaps.ts` turns the server's node states and completed depths into what `MapView`/`NodeList` draw; the server alone decides states, percent and Continue.
- Target depth: the shared `DepthTryOut` switch, saved by `useSaveTarget` (`PUT /api/me/paths/{slug}/target`): the cached progress moves at once, the response is refetched (percent and Continue), a failure rolls the switch back and shows the error toast. Rings never depend on the target.
- `ProgressBar` (`role="progressbar"`, "toward <depth>"), `ContinueButton` (opens the next topic's page at its level, `/roadmaps/<path>/<topic>?level=`, or selects the fork node so its panel opens; "finished" note with an offer to aim deeper when `next` is null).
- Map and list are item 5's, with optional props: `nodeStates`, `completedDepths` (amber ring arcs, check badge on done nodes, no "Start here" flag for students).
- Strings: namespace `my-roadmap` (EN and AR). Journeys: `frontend/e2e/my-roadmap.spec.ts`.
- Unlocking (ticket 04): `useUnlocking` wraps `PUT/DELETE /api/me/paths/{slug}/topics/{topic}/levels/{depth}` and `PUT .../forks/{fork}/choice`; each answer replaces the cached progress, one request at a time, a refusal (409) shows the server message and leaves the map. Completing shows the toast "Well done ... Next: <topic>" with Undo (8 s). `studentPanel` builds the `StudentExtras` that `TopicPanel` accepts (locked note naming the topics, fork choice, `LevelActions`: complete, "You completed this level" + Undo, "Go deeper", Done/Not done checklist rows). Focus moves to the done row after completing. No animation, so reduced motion needs no guard.
- The topic panel here is the summary of `roadmap-map` (state chip, goal, hours, "Open step") at the saved target; a fork's panel keeps the branch choice (`studentPanel` fork extras). Completing, undoing, "Go deeper", the checklist state and the locked note live on the topic page (`topic-page`), which builds them with `studentPanel` too.
- Deviation: the toast has Undo only (the toast API has one action), so the fork is reached through "Continue" and the node.

## Level actions on the topic page (item 24)
`studentPanel` and `LevelActions` (complete, undo, Go deeper, checklist, locked note) are also used by the topic page (`topic-page/LoadedTopic.tsx`), with the same API calls and cached progress key.
