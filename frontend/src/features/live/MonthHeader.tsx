/** The month title with the previous and next buttons (arrows mirror in RTL). */
import { useTranslation } from "react-i18next";
import { ChevronBack, ChevronForward } from "../../design-system";
import styles from "./MonthHeader.module.css";

interface MonthHeaderProps {
  title: string;
  onPrevious: () => void;
  onNext: () => void;
}

export function MonthHeader({ title, onPrevious, onNext }: MonthHeaderProps) {
  const { t } = useTranslation();
  return (
    <div className={styles.header}>
      <button
        type="button"
        className={styles.step}
        aria-label={t("live:calendar.previousMonth")}
        onClick={onPrevious}
      >
        <ChevronBack />
      </button>
      <h2 className={styles.title} aria-live="polite">
        {title}
      </h2>
      <button
        type="button"
        className={styles.step}
        aria-label={t("live:calendar.nextMonth")}
        onClick={onNext}
      >
        <ChevronForward />
      </button>
    </div>
  );
}
