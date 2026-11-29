/** The small ring on a resource row (design O03): how many of its five details are filled; teal from four, amber below. Its text names the count for a screen reader. */
import { useTranslation } from "react-i18next";
import { COMPLETE_AT, DETAIL_TOTAL } from "./detailCount";
import styles from "./DetailRing.module.css";

const CIRCUMFERENCE = 88; // design: stroke-dasharray of the r=14 circle

export function DetailRing({ count }: { count: number }) {
  const { t } = useTranslation("path-editor");
  const text = t("resource.ring", { n: count, total: DETAIL_TOTAL });
  return (
    <span className={styles.ring} title={text} role="img" aria-label={text}>
      <svg viewBox="0 0 36 36" aria-hidden="true" className={styles.svg}>
        <circle cx="18" cy="18" r="14" className={styles.track} />
        <circle
          cx="18"
          cy="18"
          r="14"
          className={count >= COMPLETE_AT ? styles.done : styles.arc}
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={Math.round(CIRCUMFERENCE * (1 - count / DETAIL_TOTAL))}
        />
      </svg>
      <span className={styles.label} aria-hidden="true">{`${count}/${DETAIL_TOTAL}`}</span>
    </span>
  );
}
