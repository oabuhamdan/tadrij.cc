# design-system (shared, owned by roadmap items 1 and 2)

The look of every screen, from the design system board (`project/Main.dc.html`) and the states board (`project/StatesAR.dc.html`), canvas version 1794946293-bec5. Screens import components from `src/design-system` (`index.ts`) and never restyle them. See them all at `/design-system` (dev and e2e builds only, `src/features/design-preview/`).

## Files
- `tokens.css`: the only file with raw colour values (Stylelint `color-no-hex` elsewhere). Groups: brand teal, amber, text and neutrals, error; depth stripes, trail and ring tracks (`--color-depth-off`, `--color-trail`, `--color-ring-track*`, used by the depth switch and item 5's map); panel identity (`--color-panel-<student|owner|admin>-<bg|fg>`); overlays (`--color-on-ink-*`, `--color-scrim`); illustration palette (`--illus-p01..p12-*` portraits in the board's order layla, sara, omar, yousef, reem, khaled, nour, muna, ahmad, hiba, sameer, rana; `--illus-cover-neutral` placeholder cover; shades precomputed from the board's `shade()`); type (`--font-*`, sizes display 52 to micro 12, weights 400 to 700); radii (`--radius-xs` 8 to `--radius-card-lg` 26, `--radius-pill`); shadows (menu, card hover, button hover, segment, available); layout (`--layout-max`, `--gutter` 24px or 16px on phones, control heights 56/42/34, `--touch-min` 44, z-index header/overlay/toast); motion and the focus ring.
- Breakpoints are constants (media queries cannot read custom properties): phone menu at `width <= 900px`, panel side menu stacked at `width <= 1023px`.
- `fonts.css`: IBM Plex Sans (latin, latin-ext) and IBM Plex Sans Arabic (Arabic only), 400 to 700, woff2 from `@fontsource/*` (OFL-1.1), bundled and served by the app (CSP `font-src 'self'`). `--font-ui` puts Plex Sans first, so Latin words and digits use it and Arabic falls through to Plex Sans Arabic.
- `base.css`: page colours, focus ring, `.visually-hidden`, everything animated switched off under `prefers-reduced-motion: reduce`.
- `strings.{en,ar}.json`: namespace `design-system`, the generic labels components bring (loading, retry, close, undo, dismiss, skip to content, required, locked, `depth.*`, `avatar.illustrated`, `thumb.placeholder`). Screens pass their own titles and bodies.

## Components (when to use)
- `Button` / `ButtonLink` / `IconButton`: an action (`button`), an action that navigates (router link), an icon-only action (required `label`). Variants `primary`, `secondary` (optional leading `icon`), `accent` ("go deeper"), `contribute`, `danger-text`; sizes `lg` 56, `md` 42, `sm` 34; `arrow` adds a chevron pointing forward in the reading direction. A locked action is a disabled `Button`.
- `Tag`: tones `level`, `owner`, `live` (red dot), `soon` (dashed), `accepted` (check).
- `Card`: a bordered surface; `interactive` lifts 4px on hover; `to` makes the whole card one link.
- `Field`: label, `input` / `textarea` / `select` (`as`), hint, translated `error` (sets `aria-invalid` and `aria-describedby`); `required` is announced by the control, the visible marker is hidden from screen readers.
- `Alert`: inline message; `error` is `role="alert"`, the others `role="status"`.
- `ToastProvider` (mounted once in `src/app/App.tsx`) and `useToast().show({message, action?, durationMs?})`: one toast at a time in a polite live region; 5 s, or 8 s with an action ("Undo" by default); paused while hovered or focused; Escape or the close button dismisses. While a `Modal` is open the toast renders inside it (`ToastOutlet`), because an open modal makes the rest of the page inert, the top layer included.
- `Modal`: native `<dialog>` with `showModal()`; labelled by its title, focus moves in, Tab wraps inside, Escape closes, focus returns to the opener, page scroll locked. `size="full"` for the phone menu, `size="sheet"` for a bottom sheet (top at 72px, drawn handle; the roadmap-map topic sheet).
- `LoadingState`: skeleton marked `aria-busy`, status text ("Loading…" or `label`) only after 2 s (a timer); shimmer off under reduced motion.
- `ErrorState`: `role="alert"`, broken-trail picture, title, body, required `onRetry` ("Try again"), optional `secondaryAction`.
- `EmptyState`: dashed box, title, body, optional `illustration="trail"`, up to two actions.
- `SkipLink`: first element of every layout, jumps to `<main id="main">`.
- `Avatar({name, size, photoUrl?, portrait?, decorative?})`: a person. Draws the photo when `photoUrl` is `https:` and loads (lazy, `alt` = name), else the illustrated `portrait` (labelled "Illustrated portrait: name"), else the initial (first grapheme, `initial.ts`) on the student panel colours. `decorative` when the name is printed next to it.
- `AvatarStack({people, size, label})`: overlapping decorative avatars (3px surface ring, -14px overlap) and the visible `label`, its only accessible text.
- `Thumb({height, coverUrl?, label?, decorative?})`: a path or course cover. Draws the `https:` cover (lazy, `object-fit: cover`, `alt` = label, empty when decorative) or the one neutral placeholder (SVG trail with three nodes on `--illus-cover-neutral`) when there is no cover or it fails to load; hidden from screen readers when decorative, else `role="img"` labelled `thumb.placeholder`. Never mirrors in RTL; the fixed height avoids layout shift.
- `DepthSwitch({value, onChange, label?, disabledDepths?})`: controlled radiogroup of the three depths (`Depth`, `DEPTHS` in `depth.ts`) with stripes; roving tabindex; ArrowLeft/Right move to the visually previous/next radio (so in Arabic ArrowLeft goes deeper), Up/Down, Home/End, wrapping. Below a 400px switch width (container query) the stripes sit above the label so each radio fits on phones. Saving and toasts belong to the screen.
- `StatTile({label, value, caption?, trend?})`: ink tile; the value uses Latin digits in both languages and counts up once over 800 ms (`useCountUp`, ease-out from `countUp.ts`), at once under reduced motion; screen readers read only the final value; `trend` (two or more numbers) draws the amber line (`sparkline.ts`).
- Icons (`ChevronForward`, `CheckIcon`, `CloseIcon`, `MapIcon`): decorative, `aria-hidden`.

Component styles are CSS Modules (`Thing.module.css`) using tokens and logical properties only (Stylelint).

## Portraits and media
- Portrait keys map to the `Avatar` board's people in order: p01 layla, p02 sara, p03 omar, p04 yousef, p05 reem, p06 khaled, p07 nour, p08 muna, p09 ahmad, p10 hiba, p11 sameer, p12 rana. Traits (hair long/short/curly, hijab, beard, glasses) are data in `portraits.ts`; colours are `--illus-<key>-*` tokens. The sample names are design data, never product logic.
- Media rule (CLAUDE.md "Media"): `Avatar` and `Thumb` accept only full `https:` URLs from the API (`media.ts`); anything else, or an image that fails to load, draws the illustration. No media file lives in the repo; the CSP limits the hosts.
