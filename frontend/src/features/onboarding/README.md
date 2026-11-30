# onboarding (frontend)

The onboarding flow at `/onboarding` (screen S01, design note `n_S01`), where sign-up lands.

- Route: `/onboarding` (`routes.tsx`, lazy `OnboardingPage`), no site navbar or footer: `OnboardingLayout` is its own centred column (max 480 px).
- Endpoints: `GET /api/onboarding` (`useOnboardingState`, preselects saved answers; a skipped depth stays unselected), `PUT /api/onboarding` (`useSaveOnboarding`, on Next from the depth question and on "Skip for now"), `GET /api/paths` (`usePathHours`, the hours on the depth cards), `GET /api/viewer` through the shell.
- Steps: `onboardingFlow.ts` is a pure reducer (goal, experience, depth, suggestion); Next needs an answer, Back keeps answers, Back on the first question goes Home. Skip saves with the depth picked so far, else none (the API stores Essentials).
- Goals: question 1 lists the paths themselves from `GET /api/onboarding/goals` (`useGoals`): a card per path (monogram of the title, title, field name, "Coming soon" tag) plus "Not sure yet" (`NOT_SURE`, saved as `goal: null`; a revisit preselects it once the person answered past question 1). With more than one field, `FieldChips` narrow the cards client side (`goalFilter.ts`). Loading, empty and error with retry. A preselected path that is not offered is dropped.
- Components: `GoalStep`, `ExperienceStep`, `DepthStep` (with `DepthRing`) over the generic `ChoiceGroup` radiogroup (roving tabindex, arrows follow the reading direction), `StepProgress` ("Step n of 3"), `SuggestionStep` (real title, audience and hours line, `RoutePreview` SVG from `GET /api/paths/{slug}/map` via the map page's layout helpers, `OwnerRow`, "Start path" to `/my/roadmap`).
- Visitors are sent to `/sign-up`; a failed save shows an alert with "Try again"; a 401 goes to sign-up.
- Strings: namespace `onboarding` (EN and AR). Journeys: `frontend/e2e/onboarding.spec.ts`.
- Carried route (spec feature 4): `carriedRoute.ts` validates `?path=<slug>&depth=<name>` (bad or repeated values dropped). Producers: landing picker and map sign-up links, through `signUpHref`/`onboardingHref` in `sitePaths.ts`; `AuthPage` keeps the params on its tabs and lands on `onboardingHref`. `OnboardingPage` preselects depth and the carried path as the goal (a carried value beats saved answers) and sends `path` in the save.
