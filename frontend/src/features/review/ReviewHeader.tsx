/** O06 header: title, subtitle, and the day's progress ring with "N left of M" (or "You finished all") and the average line. */
import { useTranslation } from "react-i18next";
import styles from "./ReviewHeader.module.css";

const CIRCUMFERENCE = 113; // design: stroke-dasharray of the r=18 circle

interface ReviewHeaderProps {
  waiting: number;
  decidedToday: number;
  reviewDays: number | null;
  targetDays: number;
}

export function ReviewHeader({ waiting, decidedToday, reviewDays, targetDays }: ReviewHeaderProps) {
  const { t } = useTranslation("review");
  const total = decidedToday + waiting;
  const share = total === 0 ? 1 : decidedToday / total;
  return (
    <header className={styles.header}>
      <div className={styles.text}>
        <h1 className={styles.title}>{t("title")}</h1>
        <p className={styles.lead}>{t("lead")}</p>
      </div>
      <div className={styles.progress}>
        <svg viewBox="0 0 44 44" className={styles.ring} role="img" aria-label={t("header.ringAria", { done: decidedToday, total })}>
          <circle cx="22" cy="22" r="18" className={styles.track} />
          <circle cx="22" cy="22" r="18" className={styles.arc} strokeDasharray={CIRCUMFERENCE} strokeDashoffset={Math.round(CIRCUMFERENCE * (1 - share))} />
        </svg>
        <span className={styles.numbers}>
          <strong className={styles.line}>{waiting > 0 ? t("header.left", { left: waiting, total }) : t("header.finished")}</strong>
          {reviewDays !== null ? <span className={styles.average}>{t("header.average", { count: reviewDays, target: targetDays })}</span> : null}
        </span>
      </div>
    </header>
  );
}
