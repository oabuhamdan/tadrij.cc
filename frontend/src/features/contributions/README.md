# contributions (frontend)

Community contributions: a learner suggests a resource for a topic level, the path owner accepts it, everyone sees accepted ones. Backend in `backend/app/contributions/`.

## Community block (feature `community`)
- `CommunityBlock` is "From the community" in the topic panel. `RoadmapMapPage` renders it through the `children` render function of `TopicPanel`/`TopicBody`, which receives `{ depth }` (the open level tab, null for a fork or milestone). Item 7 reuses it for the student map.
- Data: `GET /api/paths/{slug}/contributions?topic&depth&limit&offset` (`useCommunity`, 12 per page). "Show more" fetches the next page and stops on an empty page, never on `total` (rows with a bad link can be dropped, so `total` may exceed what is returned).
- `UsefulButton` / `useUsefulVote`: `PUT`/`DELETE /api/contributions/{id}/useful`, optimistic with rollback. A visitor's button links to sign-in with `?next`; the viewer's own contribution is disabled.
- A visitor sees "Sign up to contribute to this topic" (sign-up with `?next`); a signed-in student gets the optional `action` slot (the contribute form, feature `submit`).
- Titles are text with `dir="auto"`; links pass `safeHttpsUrl` and open with `target="_blank" rel="noopener noreferrer nofollow ugc"`; author names are text.
- Strings: namespace `contributions` (EN and AR).
- Journeys: `frontend/e2e/contributions.spec.ts`.
