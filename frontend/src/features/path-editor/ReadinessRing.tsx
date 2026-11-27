/** The header's readiness ring (O03): amber arc over a track, the percent and "Ready" inside. */
import { useTranslation } from "react-i18next";
import styles from "./ReadinessRing.module.css";

const CIRCUMFERENCE = 151; // design: stroke-dasharray of the r=24 circle

export function ReadinessRing({ percent }: { percent: number }) {
  const { t } = useTranslation("path-editor");
  return (
    <div className={styles.ring} role="img" aria-label={t("header.readyAria", { percent })}>
      <svg viewBox="0 0 60 60" aria-hidden="true" className={styles.svg}>
        <circle cx="30" cy="30" r="24" className={styles.track} />
        <circle
          cx="30"
          cy="30"
          r="24"
          className={styles.arc}
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={Math.round(CIRCUMFERENCE * (1 - percent / 100))}
        />
      </svg>
      <span className={styles.label} aria-hidden="true">
        <strong className={styles.percent}>{`${percent}%`}</strong>
        <span className={styles.caption}>{t("header.ready")}</span>
      </span>
    </div>
  );
}
