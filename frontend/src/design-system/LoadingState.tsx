/**
 * The loading skeleton (`StatesAR.dc.html`, "Loading: map and card skeleton"): grey blocks at
 * once, and the "Loading…" text only after 2 s so a short wait does not flicker words.
 */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import styles from "./States.module.css";

/** design note: the text appears after two seconds only (states board). */
export const LOADING_TEXT_DELAY_MS = 2000;

interface LoadingStateProps {
  /** The screen's own wait text ("Preparing your map…"); "Loading…" by default. */
  label?: string;
}

/**
 * Skeleton blocks marked busy (hidden from screen readers: they carry no content) and a status
 * line beside them, outside the busy part, so its text is announced once it appears.
 */
export function LoadingState({ label }: LoadingStateProps) {
  const { t } = useTranslation();
  const [showText, setShowText] = useState(false);
  useEffect(() => {
    // A timer, not the app clock: it measures this wait, not the time of day.
    const timer = window.setTimeout(() => {
      setShowText(true);
    }, LOADING_TEXT_DELAY_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, []);
  return (
    <div className={styles.loading}>
      <div className={styles.skeleton} aria-busy="true" aria-hidden="true">
        <span className={`${styles.bone} ${styles.boneTitle}`} />
        <span className={`${styles.bone} ${styles.boneLine}`} />
        <span className={styles.boneBlock}>
          <span className={`${styles.bone} ${styles.boneDot}`} />
          <span className={`${styles.bone} ${styles.boneLink}`} />
          <span className={`${styles.bone} ${styles.boneDot}`} />
          <span className={`${styles.bone} ${styles.boneLink}`} />
          <span className={`${styles.bone} ${styles.boneDot}`} />
        </span>
      </div>
      <p role="status" className={styles.loadingText}>
        {showText ? (label ?? t("design-system:loading")) : null}
      </p>
    </div>
  );
}
