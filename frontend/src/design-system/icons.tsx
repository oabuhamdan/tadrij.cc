/**
 * Decorative icons and state illustrations drawn from the design boards (`Main.dc.html`,
 * `StatesAR.dc.html`). All are `aria-hidden`: the control or text next to them carries the name.
 * Colours come from tokens through `icons.module.css` (no raw values here).
 */
import styles from "./icons.module.css";

interface IconProps {
  /** Pixel size of the square icon. */
  size?: number;
  className?: string;
}

/**
 * The "forward" chevron: drawn pointing left (forward in Arabic) and mirrored in left-to-right
 * pages, so it always points the reading direction's way.
 */
export function ChevronForward({ size = 18, className }: IconProps) {
  return (
    <svg
      className={[styles.forward, className].filter(Boolean).join(" ")}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M15 6l-6 6 6 6" />
    </svg>
  );
}

/**
 * The "back" chevron of the back bar (SiteHeader.dc.html): drawn pointing right (back in Arabic)
 * and mirrored in left-to-right pages.
 */
export function ChevronBack({ size = 18, className }: IconProps) {
  return (
    <svg
      className={[styles.back, className].filter(Boolean).join(" ")}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M9 6l6 6-6 6" />
    </svg>
  );
}

/** Three lines: the navbar's "Menu" button on a phone (M01). */
export function MenuIcon({ size = 20, className }: IconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M4 7h16M4 12h16M4 17h16" />
    </svg>
  );
}

/** A check mark in the current text colour (accepted tag, toast). */
export function CheckIcon({ size = 14, className }: IconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M5 12l5 5 9-10" />
    </svg>
  );
}

/** A cross in the current text colour (close buttons). */
export function CloseIcon({ size = 18, className }: IconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}

/** The folded map used as the secondary button's leading icon on the board ("See the map"). */
export function MapIcon({ size = 20, className }: IconProps) {
  return (
    <svg
      className={[styles.brandStroke, className].filter(Boolean).join(" ")}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2z" />
    </svg>
  );
}

/** A dotted trail between a start and an end point (states board, "new student" empty state). */
export function TrailIllustration() {
  return (
    <svg width="120" height="80" viewBox="0 0 120 80" aria-hidden="true" focusable="false">
      <path
        className={styles.trail}
        d="M110 64 C 80 64, 80 20, 50 20 S 20 50, 10 40"
        strokeWidth="4"
        strokeDasharray="2 9"
        fill="none"
        strokeLinecap="round"
      />
      <circle className={styles.start} cx="110" cy="64" r="9" />
      <circle className={styles.goal} cx="10" cy="40" r="9" strokeWidth="3" />
    </svg>
  );
}

/** A trail broken by a red cross (states board, "the road broke for a moment" error). */
export function BrokenTrailIllustration() {
  return (
    <svg width="56" height="56" viewBox="0 0 56 56" aria-hidden="true" focusable="false">
      <path className={styles.walked} d="M8 44 C 18 44, 20 28, 28 28" strokeWidth="4" fill="none" strokeLinecap="round" />
      <path
        className={styles.trail}
        d="M36 22 C 40 18, 44 14, 48 12"
        strokeWidth="4"
        strokeDasharray="2 8"
        fill="none"
        strokeLinecap="round"
      />
      <path className={styles.cross} d="M30 22l6 6M36 22l-6 6" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

/** The GitHub mark (Octicons `mark-github`, MIT licence), drawn in the current text colour. */
export function GithubIcon({ size = 20, className }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 16 16" fill="currentColor" aria-hidden="true" focusable="false">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
    </svg>
  );
}
