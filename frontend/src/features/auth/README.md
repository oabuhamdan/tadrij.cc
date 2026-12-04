# auth (frontend)

The sign-in and sign-up screen P12 (roadmap item 3, canvas version 1795091191-02be). Features 1 `sign-up` and 2 `sign-in` (frontend); sign out lives in the shell (`src/app/shell/useSignOut.ts`).

## Routes

| Path | Page |
|---|---|
| `/sign-up` | `AuthPage` with the "Create account" tab |
| `/sign-in` | `AuthPage` with the "Sign in" tab |

`?next=<path>` is carried between the tabs and to "Sign in instead" when `safeNext` accepts it.

## Endpoints

- `POST /api/auth/sign-up` (`useSignUp`): 201 is the new viewer, set straight into `VIEWER_QUERY_KEY`; every other query is invalidated.
- `POST /api/auth/sign-in` (`useSignIn`): 200 is the viewer, handled the same way (`switchViewer.ts`).
- `GET /api/viewer` through the shell's `useViewer`; `GET /api/site` (`useSiteInfo`) for the forgot-password note.

## Pieces

- `AuthPage`: `SiteLayout` (back to Home, crumb "Sign in and sign up"), tab title "Create account · <brand>". Form card at the inline start, aside beside it; they stack when narrow. Viewer loading shows `LoadingState` in the card.
- `AuthTabs`: `tablist` in design order (Create account, Sign in), one address per tab, navigation with `replace` keeping `next`, roving focus; arrow keys follow the reading direction, Home and End jump.
- `SignUpForm`: name, email (`dir="ltr"`, lined up with the other fields in Arabic), password with the "At least 8 characters." hint. Busy button while sending.
- `SignInForm`: email (`autoComplete="username"`, LTR) and password (`current-password`), "Forgot your password?", busy button, the staff hint.
- `ForgotPassword`: the link to `/forgot-password`.
- `signUpRules.ts` (`validateSignUp`) mirrors `backend/app/auth/schemas.py`; `signUpMessages.ts` maps a field and a reason, from the browser or a 422, to the field's text.
- `safeNext.ts`: `safeNext`, `withNext`.

## Rules

- design note `n_P12`: Sign up goes to onboarding (`ONBOARDING_PATH`, item 6); "Keep browsing without an account" goes to the roadmaps.
- A signed-in viewer never sees the page: they go (replace) to a safe `next`, else `/dashboard`. Straight after sign-up they go to onboarding, except when `next` is an `/invite/<token>` path (`signUpArrival`): then back to the invitation so the invitee can accept it.
- `next` is used only when it is an in-app path: one leading `/`, no `//`, no backslash, no control characters, at most 512 characters, not `/sign-in` or `/sign-up`.
- The browser checks the server's rules so each field says what is wrong at once; the server stays the authority and its 422 reasons show the same texts. 409 shows "An account with this email already exists." with "Sign in instead"; 429 and anything else show their alerts.
- Sign in checks only that both fields are filled (the server does not reveal its rules). A 401, whichever was wrong, shows "Email or password is incorrect.", clears the password and focuses the email; 429 and anything else show their alerts. Success goes to a safe `next`, else `/dashboard` (design note `n_P12`: sign in → S02).
- Account email (item `account-email`, ADR 0016): `/verify-email?token=` confirms on arrival (`VerifyEmailPage`); `/forgot-password` always shows the same generic confirmation; `/reset-password?token=` uses the sign-up password rules, success links to sign in, a bad token links back to forgot-password. `VerifyEmailNotice` (rendered by `SiteLayout` and `PanelLayout`) shows for signed-in viewers with `email_verified` false, with Resend and a per-session dismiss; tokens travel only in request bodies.
- `GoogleButton` (sign-in and sign-up tabs) shows only when `GET /api/site` has `google_sign_in`; a plain `<a>` to `/api/auth/google/start?next=` (safe next only), no Google script. `?error=google` shows a generic alert.

Tests: `signUpRules.test.ts`, `safeNext.test.ts`; journeys `frontend/e2e/sign-up.spec.ts`, `frontend/e2e/sign-in.spec.ts`, `frontend/e2e/account-email.spec.ts`.
