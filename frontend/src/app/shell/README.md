# shell

The frame every public page and every panel screen is drawn in (spec features 3 `site-shell` and 4 `panel-shell`; design `SiteHeader`, `SiteFooter`, `M01-MobileMenu`, `PanelSide`, canvas version 1794946293-bec5). Owned by item 2; later items consume it through `index.ts`.

## Use it in a page

```tsx
usePageTitle(t("roadmaps:title"));           // "Roadmaps · <brand>"; no argument on Home
<SiteLayout active="roadmaps" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("roadmaps:title")}>
  …page content…
</SiteLayout>
```

- `SiteLayout({active?, back?, crumb?, children})`: skip link, navbar, the back bar when `back` is given (every page except Home), `<main id="main">`, footer.
- `active` is one of the public sections (six, plus Missing in Arabic) and is underlined with `aria-current="page"`.

## Use it in a panel screen

```tsx
usePageTitle(t("owner:students.title"));
<PanelLayout panel="owner" active="students" back={{ to: HOME_PATH, label: t("app:back.home") }}
  crumb={t("owner:students.title")} badges={{ contrib: toReview }}>
  …screen content…
</PanelLayout>
```

- `PanelLayout({panel, active, back?, crumb?, badges?, children})`: skip link, the navbar in panel mode, the back bar when `back` is given, `PanelSide` beside `<main id="main">` (280px at the inline start; stacked above the content under 1024px), footer. `active` and the `badges` keys are typed to that panel's items.
- Guard (`PanelGuardState`, drawn in `SiteLayout`): viewer loading shows `LoadingState`; a visitor, or a failed viewer call, sees "Sign in to open your panel" with Sign in (`/sign-in?next=<this path and search>`, so signing in comes back here); a viewer without this panel sees "You do not have this panel" with a link to their first panel and Back to home. Nothing of the panel renders in these states. An admin also enters the owner panel (`canEnterPanel(viewer, panel)` in `viewer.ts`: a panel needs itself, the owner panel also admits `admin`); the avatar and phone menus still list only the viewer's own panels. The owner side menu of an admin without the owner panel carries `?path=` in its links. **The guard is presentation only: every panel endpoint authorizes by role and ownership on the server.**
- Badges come from the screen's own data (items 12, 14, 17, 20); a count of 0 or none draws nothing, and a count is read as "3 new".

## Pieces

- `SiteHeader`: logo, the six sections, language button, account area. Visitor: Sign in, Sign up. Signed in (student mode): My panel and `AccountMenu`. While the viewer loads the account area is a blank box of fixed width. Under 900px only the logo and `PhoneMenu` show.
- `AccountMenu`: avatar button (`aria-haspopup="menu"`) and a `role="menu"` listing only the viewer's panels, then a separator and "Sign out" (error text colour). Arrow keys, Home and End move; Escape closes and gives focus back to the button; a click outside or Tab closes it.
- `useSignOut` (item 3): `POST /api/auth/sign-out`, then Home, the viewer set to a visitor and every other query reset; a failure shows the toast "Could not sign out. Try again." and keeps the person signed in.
- `BackBar`: Back link (chevron mirrored by direction) and the breadcrumb `nav`.
- `SiteFooter` (links Sponsors and Missing in Arabic, `MISSING_ARABIC_PATH`): tagline, the "Learn" and brand link groups (Sign in for a visitor, My panel when signed in), the contact email from `GET /api/site` (left out while loading or on error), language button, "© year" from the app clock.
- `PhoneMenu` (M01): "Menu" button and a full-screen `Modal` (focus trap, Escape, focus return) with the logo, Sign up and Sign in or the viewer's card (name, panel count, a link per panel) followed by "Sign out", the six sections and the language button. Any link closes it.
- `LanguageButton`: shows the other language's name and is labelled in that language.
- `PanelHeader` (panel mode): logo, the panel name chip, View site, language button, `AccountMenu`; no public sections. Under 900px: logo, chip (ellipsis if long) and `PhoneMenu`.
- `PanelSide`: identity block (initial square in `--color-panel-<panel>-*`, name, panel title), the panel's items (`panelItems.ts`, addresses from `PANEL_PATHS`) on a dashed trail with `aria-current="page"` on the active one, badges, and "Your other panels" (hidden when the viewer has no other panel).
- `PhoneMenu` in a panel (`PhonePanelBlock`): the viewer's name and panel, the panel's items (current marked), the other panels, then the six sections.

## Site paths

`sitePaths.ts` names every address the shell links to: `/`, the sections (`/roadmaps`, `/courses`, `/live`, `/calendar`, `/trainers`, `/contact`), `/sign-in` and `/sign-up` (item 3), `ONBOARDING_PATH` `/onboarding` where sign-up lands (item 6), and each panel's items (`/dashboard`, `/my/…`; `/owner`, `/owner/…`; `/admin`, `/admin/…`). The feature that serves a page serves exactly that path; until it lands the link shows not found. `roadmapPath(slug)` gives a path's map address (`/roadmaps/<slug>`, item 5).

## Viewer

`useViewer()` reads `GET /api/viewer` (query key `VIEWER_QUERY_KEY`, 60 s stale) and returns `{status: "loading" | "ready", viewer: {display_name, panels} | null}`. A failed call counts as a visitor, so the navbar never shows an error. The panels come in the order student, owner, admin.

Item 3 (`auth`) fills `current_viewer` on the backend, sets `VIEWER_QUERY_KEY` from the sign-up and sign-in answers, and signs out through `useSignOut` from `AccountMenu` and `PhoneMenu` (in panel mode too). The menus are a presentation of the viewer only; every panel endpoint still checks access on the server.

## Rules

- design note `n_comp`: the back bar is on every screen except Home.
- design note `s_panels`: the avatar menu, the phone card and "Your other panels" list only the panels the viewer has.
- design note `n_comp`: the panel side menu has different items for student, path owner and admin.
- The SiteHeader logo is used everywhere, the phone menu included (M01 draws another; spec decision).
- Journeys: `frontend/e2e/site-shell.spec.ts`, `frontend/e2e/shell.spec.ts`, `frontend/e2e/panel-shell.spec.ts`.
