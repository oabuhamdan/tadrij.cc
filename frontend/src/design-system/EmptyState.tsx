/**
 * Nothing to show yet (`Main.dc.html` empty state, `StatesAR.dc.html` empty cards): says what is
 * missing and what the person can do, so an empty screen is never a dead end.
 */
import type { ReactNode } from "react";
import { TrailIllustration } from "./icons";
import styles from "./States.module.css";

interface EmptyStateProps {
  title: string;
  body?: string;
  /** "trail": the dotted start-to-goal trail from the states board. */
  illustration?: "trail";
  /** Up to two actions (a `Button` or `ButtonLink` each), the first one primary. */
  primaryAction?: ReactNode;
  secondaryAction?: ReactNode;
  /** 1 when the state is the whole page (the panel guard). */
  headingLevel?: 1 | 2 | 3;
}

/** A dashed box with the screen's own title, body and actions. */
export function EmptyState({ title, body, illustration, primaryAction, secondaryAction, headingLevel = 2 }: EmptyStateProps) {
  const Heading = headingLevel === 1 ? "h1" : headingLevel === 3 ? "h3" : "h2";
  return (
    <div className={`${styles.centered} ${styles.empty}`}>
      {illustration === "trail" ? <TrailIllustration /> : null}
      <Heading className={styles.title}>{title}</Heading>
      {body ? <p className={styles.body}>{body}</p> : null}
      {primaryAction || secondaryAction ? (
        <div className={styles.actions}>
          {primaryAction}
          {secondaryAction}
        </div>
      ) : null}
    </div>
  );
}
