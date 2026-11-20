/** The "3 of 12 lessons finished" bar of a tracked course (`role="progressbar"`, named after the course). */
import { useTranslation } from "react-i18next";
import styles from "./LessonProgress.module.css";

interface LessonProgressProps {
  courseTitle: string;
  done: number;
  total: number;
}

export function LessonProgress({
  courseTitle,
  done,
  total,
}: LessonProgressProps) {
  const { t } = useTranslation();
  const text = t("courses:course.progress", { done, count: total });
  return (
    <div className={styles.wrap}>
      <div
        className={styles.track}
        role="progressbar"
        aria-label={courseTitle}
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={done}
        aria-valuetext={text}
      >
        <span
          className={styles.fill}
          style={{ inlineSize: `${total > 0 ? (done / total) * 100 : 0}%` }}
        />
      </div>
      <span className={styles.text}>{text}</span>
      {done === total && total > 0 ? (
        <strong className={styles.all}>
          {t("courses:course.allFinished")}
        </strong>
      ) : null}
    </div>
  );
}
