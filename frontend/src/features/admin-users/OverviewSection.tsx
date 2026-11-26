/** A white A01 card with its title row (title left, an optional link or legend at the end). */
import { useId, type ReactNode } from "react";
import styles from "./OverviewSection.module.css";

interface OverviewSectionProps {
  title: string;
  /** Shown at the end of the title row. */
  aside?: ReactNode;
  className?: string;
  /** Drop the inner padding so a table can touch the card's edges. */
  flush?: boolean;
  children: ReactNode;
}

export function OverviewSection({ title, aside, className, flush, children }: OverviewSectionProps) {
  const titleId = useId();
  const classes = [styles.card, flush ? styles.flush : undefined, className].filter(Boolean).join(" ");
  return (
    <section aria-labelledby={titleId} className={classes}>
      <div className={flush ? `${styles.head} ${styles.headFlush}` : styles.head}>
        <h2 id={titleId} className={styles.title}>{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  );
}
