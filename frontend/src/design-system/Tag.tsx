/** Small labels from the design system board (`Main.dc.html`, tags row). */
import type { ReactNode } from "react";
import { CheckIcon } from "./icons";
import styles from "./Tag.module.css";

/**
 * level: a learner level ("Beginner"). owner: "Path owner". live: "Live now" with a red dot.
 * soon: "More depth soon" (dashed). accepted: "Accepted by the path owner" with a check.
 */
export type TagTone = "level" | "owner" | "live" | "soon" | "accepted";

interface TagProps {
  tone: TagTone;
  children: ReactNode;
}

/** A tag in one of the board's tones; the text is the screen's own copy. */
export function Tag({ tone, children }: TagProps) {
  return (
    <span className={`${styles.tag} ${styles[tone] ?? ""}`}>
      {tone === "live" ? <span className={styles.dot} aria-hidden="true" /> : null}
      {tone === "accepted" ? <CheckIcon size={12} /> : null}
      {children}
    </span>
  );
}
