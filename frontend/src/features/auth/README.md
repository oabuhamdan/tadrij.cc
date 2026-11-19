# auth (frontend)

The sign-in and sign-up screen P12 (roadmap item 3, spec `.scratch/auth/spec.md`, canvas version 1795091191-02be). Feature 1 `sign-up` is built; feature 2 adds `/sign-in` and its form to the same page.

## Routes

| Path | Page |
|---|---|
| `/sign-up` | `AuthPage` with the "Create account" tab |

`?next=<path>` is carried between the tabs and to "Sign in instead" when `safeNext` accepts it.

## Endpoints

- `POST /api/auth/sign-up` (`useSignUp`): 201 is the new viewer, set straight into `VIEWER_QUERY_KEY`; every other query is invalidated.
- `GET /api/viewer` through the shell's `useViewer`.

## Pieces

- `AuthPage`: `SiteLayout` (back to Home, crumb "Sign in and sign up"), tab title "Create account · Masar". Form card at the inline start, aside beside it; they stack when narrow. Viewer loading shows `LoadingState` in the card.
- `AuthTabs`: `tablist` in design order (Create account, Sign in), one address per tab, navigation with `replace` keeping `next`, roving focus; arrow keys follow the reading direction, Home and End jump.
- `SignUpForm`: name, email (`dir="ltr"`, lined up with the other fields in Arabic), password with the "At least 8 characters." hint. Busy button while sending.
- `signUpRules.ts` (`validateSignUp`) mirrors `backend/app/auth/schemas.py`; `signUpMessages.ts` maps a field and a reason, from the browser or a 422, to the field's text.
- `safeNext.ts`: `safeNext`, `withNext`.

## Rules

- design note `n_P12`: Sign up goes to onboarding (`ONBOARDING_PATH`, item 6); "Keep browsing without an account" goes to the roadmaps.
- A signed-in viewer never sees the page: they go (replace) to a safe `next`, else `/dashboard`. Straight after sign-up they go to onboarding.
- `next` is used only when it is an in-app path: one leading `/`, no `//`, no backslash, no control characters, at most 512 characters, not `/sign-in` or `/sign-up`.
- The browser checks the server's rules so each field says what is wrong at once; the server stays the authority and its 422 reasons show the same texts. 409 shows "An account with this email already exists." with "Sign in instead"; 429 and anything else show their alerts.
- Not built (spec Out of Scope): "Continue with Google" and the "or with email" divider.

Tests: `signUpRules.test.ts`, `safeNext.test.ts`; journeys `frontend/e2e/sign-up.spec.ts`.
