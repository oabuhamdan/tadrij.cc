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

## My contributions (feature `my-contributions`)
- Route `/my/contributions` (`routes.tsx`, lazy `MyContributionsPage`) in the student `PanelLayout` (side item `contrib`, back to `/dashboard`). A visitor sees the panel sign-in prompt from the layout guard.
- Data: `GET /api/me/contributions?status&limit&offset` (`useMyContributions`, 20 per page, "Show more"); the four tab counts come with every page. The tab is `?status=all|in_review|accepted|changes_requested` (`ContributionTabs`, `aria-pressed`); "Not accepted" rows (declined, duplicate) show under All.
- `statusGroup.ts` maps the raw status to chip, the "when" stamp and the default note of a duplicate; `relativeAge.ts` turns a timestamp into "2 hours ago" from `useNow` (Vitest for both).
- The owner note names the path owner from the row's `path.owner_name` (`GET /api/me/contributions`); it falls back to "Path owner".
- `changes_requested` rows (`can_resend`) open `EditResendForm`, prefilled, same checks as the submit form; `POST /api/me/contributions/{id}/resend` (`useResend`) moves the row to In review, refreshes list and counts and shows a toast. 409 `not_editable` and other failures without a field show an `Alert`; field errors (including 409 duplicate link) sit on the field (`submitErrors.ts`, shared with `ContributeForm`).
- "+ Suggest a new resource" opens `ContributeDialog`; sending invalidates the list.
- Journeys: `frontend/e2e/my-contributions.spec.ts` (the resend is answered by a route stub over the real list because the shared e2e database has one changes-requested row; one real send per run because the account limit is five a minute on a frozen clock).

## Path contributions page (feature `community-page`)
- Route `/roadmaps/:slug/contributions` (public, `SiteLayout active="roadmaps"`, back to the path's map labelled with its title, crumb "Path contributions"); an unknown path shows the map's not-found state. `PathContributionsPage` loads `useRoadmapMap` (title) and `usePathOverview` (`GET /api/paths/{slug}/contributions/overview`).
- `ContributionsHero`: counting stat tiles (Latin digits, final value for screen readers; the review-time tile is absent when `review_days` is null); "Suggest a resource" links a visitor to sign-in with `?next`, opens `ContributeDialog` (path preselected) for a student, and is absent for other signed-in viewers. `HowItWorks`, `TopicFilter` (`?topic=`, `aria-pressed`, unknown values fall back to All), `ContributionCard` grid via `useCommunity` with no topic or level (same "Show more" paging and `useUsefulVote`), `TopContributors` (rolling 30 days) and `OwnerAccepts` (`ContributionSidebar.tsx`).
- Home: `CommunitySection` in `features/landing`.
- Journeys: `frontend/e2e/contributions-page.spec.ts`.

## Report link (roadmap item 20, user decision of 2026-11-30)
- `ReportLink` (small underlined "Report") sits beside the useful button on `ContributionRow` (topic panel) and `ContributionCard` (path page) for a signed-in viewer, never on the viewer's own contribution. It opens a `Modal` asking why (5 to 300 characters, same limits as a suggestion) and sends `POST /api/community/contributions/{id}/report` (`useReportContribution`). Success closes the dialog and toasts; `reportFailure.ts` maps 409 `already_reported`, 429, 404 `contribution_not_found` and 422 to their own message inside the dialog.
- Reports are handled in `features/admin-contributions`. Journeys: `frontend/e2e/admin-contributions.spec.ts`.

## Where "From the community" lives (item 24)
`CommunityBlock` and `ContributeInline` are also rendered on the topic page (`topic-page/LevelCommunity.tsx`) for the viewed level, keyed by topic and level.
