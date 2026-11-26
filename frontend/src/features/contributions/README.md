# contributions (frontend)

Community contributions: a learner suggests a resource for a topic level, the path owner accepts it, everyone sees accepted ones. Backend in `backend/app/contributions/`.

## Community block (feature `community`)
- `CommunityBlock` is "From the community" in the topic panel. `RoadmapMapPage` renders it through the `children` render function of `TopicPanel`/`TopicBody`, which receives `{ depth }` (the open level tab, null for a fork or milestone). Item 7 reuses it for the student map.
- Data: `GET /api/paths/{slug}/contributions?topic&depth&limit&offset` (`useCommunity`, 12 per page). "Show more" fetches the next page and stops on an empty page, never on `total` (rows with a bad link can be dropped, so `total` may exceed what is returned).
- `UsefulButton` / `useUsefulVote`: `PUT`/`DELETE /api/contributions/{id}/useful`, optimistic with rollback. A visitor's button links to sign-in with `?next`; the viewer's own contribution is disabled.
- A visitor sees "Sign up to contribute to this topic" (sign-up with `?next`); a signed-in student gets the optional `action` slot (the contribute form, feature `submit`).
- Titles are text with `dir="auto"`; links pass `safeHttpsUrl` and open with `target="_blank" rel="noopener noreferrer nofollow ugc"`; author names are text.

## Submit (feature `submit`)
- `ContributeInline` (button, inline form, "sent" message) is the `action` of `CommunityBlock` for a signed-in viewer; `RoadmapMapPage` passes the topic title and `path.owner` name. It is keyed by topic and level, so changing level starts closed. Focus goes to the first field on open and back to the button on Cancel; the "sent" `role="status"` takes focus and links to `/my/contributions`.
- `ContributeForm` is the shared form; `ContributeDialog` wraps it in the design-system `Modal` with path, topic and level selects from `GET /api/contributions/targets` (`useTargets`, levels limited to `available_levels`), for My contributions and the path's contributions page.
- `suggestionRules.ts` mirrors the server limits (title 3 to 160, reason 5 to 300, https link up to 2048, no control or bidi characters); server `fields` errors (422, and 409 `duplicate` on the link) map to the same fields. 409 `too_many_open` and 429 show an `Alert`; typed text is kept on every failure.
- `POST /api/paths/{slug}/topics/{topic}/contributions` (`useSubmitContribution`); the new row is in review, so the public list is not refetched.
- Strings: namespace `contributions` (EN and AR).
- Journeys: `frontend/e2e/contributions.spec.ts`.
