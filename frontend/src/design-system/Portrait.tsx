/**
 * One illustrated portrait drawn from the `Avatar` board's paths (viewBox 100x100); its fills
 * come from the `--illus-<key>-*` tokens, so no colour is computed at runtime.
 */
import type { CSSProperties } from "react";
import { PORTRAITS, type PortraitKey } from "./portraits";
import styles from "./Portrait.module.css";

interface PortraitProps {
  portrait: PortraitKey;
  /** The accessible label, or undefined to hide the picture from screen readers. */
  label?: string;
}

/** The portrait's palette as custom properties read by `Portrait.module.css`. */
function paletteOf(key: PortraitKey): CSSProperties {
  const token = (part: string) => `var(--illus-${key}-${part})`;
  return {
    "--portrait-bg": token("bg"),
    "--portrait-skin": token("skin"),
    "--portrait-neck": token("neck"),
    "--portrait-hair": token("hair"),
    "--portrait-hijab": token("hijab"),
    "--portrait-hijab-rim": token("hijab-rim"),
    "--portrait-shirt": token("shirt"),
    "--portrait-collar": token("collar"),
  } as CSSProperties;
}

/** Draws the face, hair or hijab, beard and glasses of one trait set. */
export function Portrait({ portrait, label }: PortraitProps) {
  const traits = PORTRAITS[portrait];
  const hair = traits.hijab ? null : traits.hair;
  const a11y = label ? { role: "img", "aria-label": label } : { "aria-hidden": true };
  return (
    <svg viewBox="0 0 100 100" className={styles.portrait} style={paletteOf(portrait)} {...a11y}>
      <circle cx="50" cy="50" r="50" className={styles.bg} />
      <circle cx="80" cy="18" r="9" className={styles.dot} />
      {hair === "long" ? <path d="M30 50 C 28 26 40 20 50 20 C 62 20 73 27 70 52 L 73 76 C 64 82 36 82 27 76 Z" className={styles.hair} /> : null}
      {traits.hijab ? <path d="M24 58 C 22 82 32 94 50 94 C 68 94 78 82 76 58 C 76 40 66 22 50 22 C 34 22 24 40 24 58 Z" className={styles.hijab} /> : null}
      <path d="M12 104 C 14 80 30 71 50 71 C 70 71 86 80 88 104 Z" className={styles.shirt} />
      <path d="M40 72 L 50 84 L 60 72" className={styles.collar} />
      {traits.hijab ? null : <rect x="43" y="58" width="14" height="15" rx="6" className={styles.neck} />}
      <ellipse cx="50" cy="46" rx="16" ry="19" className={styles.face} />
      {hair === "short" ? <path d="M33 43 C 31 28 42 23 50 23 C 60 23 69 28 67 43 C 64 34 58 31 50 32 C 42 31 36 35 33 43 Z" className={styles.hair} /> : null}
      {hair === "curly" ? (
        <path
          d="M33 42 C 30 30 36 22 44 22 C 47 18 56 18 59 22 C 67 22 71 30 67 42 C 66 36 62 33 60 34 C 56 30 46 30 42 34 C 38 33 34 36 33 42 Z"
          className={styles.hair}
        />
      ) : null}
      {hair === "long" ? <path d="M34 41 C 35 28 45 25 52 26 C 60 27 67 32 66 44 C 60 35 47 33 34 41 Z" className={styles.hair} /> : null}
      {!traits.hijab && traits.beard ? (
        <path d="M34 50 C 35 63 42 67 50 67 C 58 67 65 63 66 50 C 63 58 57 60 50 60 C 43 60 37 58 34 50 Z" className={styles.beard} />
      ) : null}
      {traits.hijab ? <path d="M33 44 C 33 30 41 25 50 25 C 59 25 67 30 67 44" className={styles.hijabRim} /> : null}
      <circle cx="44" cy="46" r="2" className={styles.eye} />
      <circle cx="56" cy="46" r="2" className={styles.eye} />
      <path d="M40.5 41.5 Q 44 39.5 47 41" className={traits.hijab ? styles.browHijab : styles.brow} />
      <path d="M53 41 Q 56 39.5 59.5 41.5" className={traits.hijab ? styles.browHijab : styles.brow} />
      <path d="M45 54 Q 50 58.5 55 54" className={styles.smile} />
      <circle cx="39" cy="51" r="3" className={styles.cheek} />
      <circle cx="61" cy="51" r="3" className={styles.cheek} />
      {traits.glasses ? (
        <>
          <circle cx="44" cy="46" r="5.2" className={styles.glass} />
          <circle cx="56" cy="46" r="5.2" className={styles.glass} />
          <path d="M49.2 46 L 50.8 46" className={styles.glass} />
        </>
      ) : null}
    </svg>
  );
}
