# topic-page (frontend)

The page of one topic of a path (roadmap item 24, ADR 0014). The UI says "step"; the code says topic page.

- Route: `/roadmaps/:slug/:topic` (Arabic unprefixed, English under `/en`); `roadmaps/:slug/contributions` is a static route and ranks above it. The server renders the same address for search (`backend/app/seo`); the app updates the title (`<topic> · <path>`) through `usePageTitle`.
- Data (all existing endpoints): `useRoadmapMap` (path, owner, nodes), `useTopicDetail` (levels), and for a student `useProgress` and `useUnlocking` from `my-roadmap`. A fork or milestone is redirected to `/roadmaps/<path>?topic=<slug>` (the panel).
- Level: `?level=`, else the student's saved target, else `?depth=`, cut back to the deepest written level (`useLevelParam`, `roadmap-map/levelChoice.ts`). The tabs only rewrite `?level=` (replace); the saved depth is chosen on the path page only.
- Parts: `TopicHero` (state chip for a student, h1, description, neighbours as links), `LevelSection` (shared `LevelTabs` and `LevelView`; the student's complete, undo, Go deeper, checklist and locked note come from `my-roadmap/studentPanel`; a visitor sees the sign-up prompt), `LevelCommunity` (`CommunityBlock` for the open level; the contribute form is keyed by topic and level so it is tied to the level on screen), `StepDetails` (path link and owner).
- States: skeleton, `path_not_found`, topic not found, error with retry.
- Strings: namespace `topic-page`; tab, level, community and student strings are reused by key from `roadmap-map`, `contributions` and `my-roadmap`.
- Journeys: `frontend/e2e/topic-page.spec.ts` (journeys that change data use a fresh account).
