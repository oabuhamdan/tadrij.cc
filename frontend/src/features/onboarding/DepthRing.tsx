/** The depth ring of S01: three amber segments, `filled` of them lit; drawn mirrored in Arabic by CSS. */
import styles from "./DepthRing.module.css";

const RADIUS = 40;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const GAP = 8;
const SEGMENT = (CIRCUMFERENCE - 3 * GAP) / 3;
const VISIBLE = SEGMENT - 5;

/** One segment as a dashed arc starting after the gap of the previous ones. */
function arc(index: number, color: string) {
  const start = GAP / 2 + index * (SEGMENT + GAP) + 2.5;
  return {
    stroke: color,
    strokeDasharray: `${VISIBLE.toFixed(2)} ${(CIRCUMFERENCE - VISIBLE).toFixed(2)}`,
    strokeDashoffset: -start,
  };
}

export function DepthRing({ filled }: { filled: number }) {
  return (
    <svg
      className={styles.ring}
      width="40"
      height="40"
      viewBox="0 0 88 88"
      aria-hidden="true"
    >
      {[0, 1, 2].map((index) => (
        <circle
          key={index}
          cx="44"
          cy="44"
          r={RADIUS}
          transform="rotate(-90 44 44)"
          className={styles.segment}
          style={arc(
            index,
            index < filled
              ? "var(--color-amber-strong)"
              : "var(--color-ring-track)",
          )}
        />
      ))}
    </svg>
  );
}
