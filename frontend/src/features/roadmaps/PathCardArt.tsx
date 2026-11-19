/** The card's decorative drawing: faint contour lines and the dotted trail on the path's cover colour. */
import { useLanguage } from "../../i18n/useLanguage";
import type { PathCardData } from "./usePathCards";
import styles from "./PathCardArt.module.css";
import { trailFor } from "./trail";

/** Mirrored in English so the trail starts at the inline start (top left), as in Arabic (top right). */
export function PathCardArt({ path }: { path: PathCardData }) {
  const { dir } = useLanguage();
  const trail = trailFor(path.slug, path.status === "coming_soon");
  const lastIndex = trail.dots.length - 1;
  return (
    <div className={styles.art} style={{ background: `var(--illus-cover-${path.cover_kind})` }}>
      <svg viewBox="0 0 300 160" aria-hidden="true" className={dir === "ltr" ? styles.mirrored : styles.svg}>
        <g className={styles.contours}>
          <path d="M-10 130 C 60 100 120 150 190 110 S 280 80 310 90" />
          <path d="M-10 150 C 70 120 130 170 200 130 S 290 100 310 110" />
          <path d="M-10 40 C 80 10 150 60 220 30 S 290 20 310 10" />
        </g>
        <path d={trail.d} className={styles.trail} />
        {trail.dots.map(([x, y], index) => (
          <circle
            key={`${x}-${y}`}
            cx={x}
            cy={y}
            r={7}
            className={index === 0 ? styles.start : index === lastIndex && lastIndex > 0 ? styles.goal : styles.stop}
          />
        ))}
      </svg>
    </div>
  );
}
