/** The ordered lesson buttons (number, title, length); the selected one carries `aria-current`. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import { formatLessonLength } from "./courseTime";
import styles from "./LessonList.module.css";
import type { LessonData } from "./useCourse";

interface LessonListProps {
  lessons: LessonData[];
  selected: number;
  onPick: (position: number) => void;
}

export function LessonList({ lessons, selected, onPick }: LessonListProps) {
  const { t } = useTranslation();
  return (
    <section className={styles.card} aria-labelledby="lesson-list-title">
      <strong id="lesson-list-title" className={styles.heading}>
        {t("courses:course.lessons")}
      </strong>
      <ol className={styles.list}>
        {lessons.map((lesson) => (
          <li key={lesson.position}>
            <LessonButton
              lesson={lesson}
              current={lesson.position === selected}
              onPick={onPick}
            />
          </li>
        ))}
      </ol>
    </section>
  );
}

function LessonButton({
  lesson,
  current,
  onPick,
}: {
  lesson: LessonData;
  current: boolean;
  onPick: (position: number) => void;
}) {
  const title = useLocalized(lesson.title);
  return (
    <button
      type="button"
      className={styles.lesson}
      aria-current={current ? "true" : undefined}
      onClick={() => {
        onPick(lesson.position);
      }}
    >
      <span className={styles.number}>{lesson.position}</span>
      <span className={styles.title}>{title}</span>
      <span className={styles.length} dir="ltr">
        {formatLessonLength(lesson.duration_seconds)}
      </span>
    </button>
  );
}
