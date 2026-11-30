/** One course of the catalogue: cover, size badge, roadmap pill, title, summary and trainer; the whole card links to the course page. */
import { useTranslation } from "react-i18next";
import { coursePath } from "../../app/shell";
import { Avatar, Card, Thumb } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./CourseCard.module.css";
import { formatCourseSize } from "./courseSize";
import type { CourseCardData } from "./useCourseCards";

export function CourseCard({ course }: { course: CourseCardData }) {
  const { t } = useTranslation();
  const title = useLocalized(course.title);
  const summary = useLocalized(course.summary);
  const trainer = useLocalized(course.trainer.name);
  const pathTitle = useLocalized(course.path?.title ?? { ar: "", en: "" });

  return (
    <Card to={coursePath(course.slug)}>
      <div className={styles.cover}>
        <Thumb coverUrl={course.cover_url} height={170} decorative />
        <span className={styles.play} aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24">
            <path d="M8 5v14l11-7z" className={styles.playIcon} />
          </svg>
        </span>
        <span className={styles.size}>
          {formatCourseSize(t, course.lesson_count, course.duration_minutes)}
        </span>
      </div>
      <div className={styles.body}>
        {course.path ? <span className={styles.path}>{pathTitle}</span> : null}
        <strong className={styles.title}>{title}</strong>
        <span className={styles.summary}>{summary}</span>
        <span className={styles.trainer}>
          <Avatar
            name={trainer}
            size={30}
            decorative
            portrait={course.trainer.portrait ?? undefined}
            photoUrl={course.trainer.photo_url}
          />
          {trainer}
        </span>
      </div>
    </Card>
  );
}
