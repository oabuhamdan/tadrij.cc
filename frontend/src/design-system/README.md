# design-system (shared, owned by roadmap items 1 and 2)

The look of every screen, from the design system board (`project/Main.dc.html`) and the states board (`project/StatesAR.dc.html`), canvas version 1794946293-bec5. Screens import components from `src/design-system` (`index.ts`) and never restyle them. See them all at `/design-system` (dev and e2e builds only, `src/features/design-preview/`).

## Files
- `tokens.css`: the only file with raw colour values (Stylelint `color-no-hex` elsewhere). Groups: brand teal, amber, text and neutrals, error; depth stripes, trail and ring tracks (`--color-depth-off`, `--color-trail`, `--color-ring-track*`, used by the depth switch and item 5's map); panel identity (`--color-panel-<student|owner|admin>-<bg|fg>`); overlays (`--color-on-ink-*`, `--color-scrim`); illustration palette (`--illus-p01..p12-*` portraits in the board's order layla, sara, omar, yousef, reem, khaled, nour, muna, ahmad, hiba, sameer, rana; `--illus-cover-<kind>` topic covers; shades precomputed from the board's `shade()`); type (`--font-*`, sizes display 52 to micro 12, weights 400 to 700); radii (`--radius-xs` 8 to `--radius-card-lg` 26, `--radius-pill`); shadows (menu, card hover, button hover, segment, available); layout (`--layout-max`, `--gutter` 24px or 16px on phones, control heights 56/42/34, `--touch-min` 44, z-index header/overlay/toast); motion and the focus ring.
- Breakpoints are constants (media queries cannot read custom properties): phone menu at `width <= 900px`, panel side menu stacked at `width <= 1023px`.
- `fonts.css`: IBM Plex Sans (latin, latin-ext) and IBM Plex Sans Arabic (Arabic only), 400 to 700, woff2 from `@fontsource/*` (OFL-1.1), bundled and served by the app (CSP `font-src 'self'`). `--font-ui` puts Plex Sans first, so Latin words and digits use it and Arabic falls through to Plex Sans Arabic.
- `base.css`: page colours, focus ring, `.visually-hidden`, everything animated switched off under `prefers-reduced-motion: reduce`.
- `strings.{en,ar}.json`: namespace `design-system`, the generic labels components bring (loading, retry, close, undo, dismiss, skip to content, required, locked). Screens pass their own titles and bodies.

## Components (when to use)
- `Button` / `ButtonLink` / `IconButton`: an action (`button`), an action that navigates (router link), an icon-only action (required `label`). Variants `primary`, `secondary` (optional leading `icon`), `accent` ("go deeper"), `contribute`, `danger-text`; sizes `lg` 56, `md` 42, `sm` 34; `arrow` adds a chevron pointing forward in the reading direction. A locked action is a disabled `Button`.
- `Tag`: tones `level`, `owner`, `live` (red dot), `soon` (dashed), `accepted` (check).
- `Card`: a bordered surface; `interactive` lifts 4px on hover; `to` makes the whole card one link.
- `Field`: label, `input` / `textarea` / `select` (`as`), hint, translated `error` (sets `aria-invalid` and `aria-describedby`); `required` is announced by the control, the visible marker is hidden from screen readers.
- `Alert`: inline message; `error` is `role="alert"`, the others `role="status"`.
- `ToastProvider` (mounted once in `src/app/App.tsx`) and `useToast().show({message, action?, durationMs?})`: one toast at a time in a polite live region; 5 s, or 8 s with an action ("Undo" by default); paused while hovered or focused; Escape or the close button dismisses.
- `Modal`: native `<dialog>` with `showModal()`; labelled by its title, focus moves in, Tab wraps inside, Escape closes, focus returns to the opener, page scroll locked. `size="full"` for the phone menu.
- `LoadingState`: skeleton marked `aria-busy`, status text ("Loading…" or `label`) only after 2 s (a timer); shimmer off under reduced motion.
- `ErrorState`: `role="alert"`, broken-trail picture, title, body, required `onRetry` ("Try again"), optional `secondaryAction`.
- `EmptyState`: dashed box, title, body, optional `illustration="trail"`, up to two actions.
- `SkipLink`: first element of every layout, jumps to `<main id="main">`.
- Icons (`ChevronForward`, `CheckIcon`, `CloseIcon`, `MapIcon`): decorative, `aria-hidden`.

Component styles are CSS Modules (`Thing.module.css`) using tokens and logical properties only (Stylelint).
