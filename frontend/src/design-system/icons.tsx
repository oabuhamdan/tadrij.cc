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
