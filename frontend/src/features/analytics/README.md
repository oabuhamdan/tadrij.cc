# analytics (frontend)

Google Analytics 4 behind a consent banner (roadmap item 23, feature `analytics`; ADR 0013; the
backend setting `GA_MEASUREMENT_ID` and the CSP are in `backend/app/site/` and `frontend/nginx/`).
Off unless `GET /api/site` returns a non-empty `ga_measurement_id` (dev and e2e): then no banner,
no footer button, no request to Google.

## Pieces
- `consent.ts` / `useConsent.ts`: the choice (`granted` or `denied`) in `localStorage['tadrij.analytics-consent']`; no choice shows the banner; "Cookie settings" reopens it.
- `tag.ts`: `defineTag` creates `dataLayer` and `gtag` with Consent Mode v2 denied for `ad_storage`, `ad_user_data`, `ad_personalization`, `analytics_storage` and configures with `send_page_view: false`, `allow_google_signals: false`; `loadTagScript` requests `https://www.googletagmanager.com/gtag/js?id=<ID>` once and only after Accept; `trackEvent` sends `sign_up`, `start_path` and `share` (channel) and does nothing without consent. Event parameters are typed: no email, name, account id or token can be passed. Accept grants `analytics_storage` only; advertising storage stays denied.
- `pageView.ts`: the address a page view may report: public pages only (none for panels, sign-in, sign-up, onboarding, invitations), `/p/<token>` becomes `/p`, the query keeps only the `utm_*` tags and `topic`, the language prefix is kept.
- `useAnalyticsTag` (via `AnalyticsTag`, mounted once in `app/App.tsx`): defines the tag and follows the choice on every document, so `sign_up`, `start_path` and `share` survive a full page load on onboarding and panels. `usePageViews` (in `SiteLayout`): sends `page_view` per public address once granted; panels and auth pages send none.
- Consent Mode basic: Google's script is requested only after Accept; a visitor who declines (or has not chosen) causes no request to Google, so there is no modelling of people who decline, and the banner says so.
- `ConsentBanner`: labelled non-modal region in the page flow at the top (never covers content on a phone); Accept and Decline look the same; link to `/privacy`. No design exists for it: design-system `Button` and tokens only. `CookieSettingsButton`: the footer button.

## Mounted in (additive)
`app/App` (tag), `app/shell/SiteLayout` (page views and banner), `app/shell/SiteFooter` (button), `share/ShareMenu` (`share`), `auth/AuthPage` (`sign_up`), `onboarding/OnboardingPage` ("Start" on the suggestion, `start_path`).

## Strings
Namespace `analytics` (EN and AR).
