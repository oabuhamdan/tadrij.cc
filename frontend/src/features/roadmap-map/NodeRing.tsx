/** The depth ring of a topic node: three arcs, one per level; a thin pale arc where the owner has not written that level (design: `ring()` of RoadmapMap). */
import { RING_CIRCUMFERENCE, RING_RADIUS, ringSegments } from "./nodeState";
import styles from "./NodeRing.module.css";

interface NodeRingProps {
  availableLevels: number;
  /** Levels the student completed (ascending depths); empty for a visitor. */
  completedDepths?: readonly string[];
  /** Mirror the ring in a right-to-left page, as the design does. */
  mirrored: boolean;
}

export function NodeRing({
  availableLevels,
  completedDepths = [],
  mirrored,
}: NodeRingProps) {
  return (
    <svg
      viewBox="0 0 88 88"
      aria-hidden="true"
      className={`${styles.ring} ${mirrored ? styles.mirrored : ""}`}
    >
      {ringSegments(availableLevels, completedDepths.length).map((segment) => (
        <circle
          key={segment.offset}
          cx="44"
          cy="44"
          r={RING_RADIUS}
          transform="rotate(-90 44 44)"
          strokeLinecap="round"
          strokeDasharray={`${segment.length.toFixed(2)} ${(RING_CIRCUMFERENCE - segment.length).toFixed(2)}`}
          strokeDashoffset={(-segment.offset).toFixed(2)}
          className={
            segment.completed
              ? styles.completed
              : segment.written
                ? styles.written
                : styles.empty
          }
        />
      ))}
    </svg>
  );
}
