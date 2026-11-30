/** One tracked course (S04 row): cover, trainer and lesson line, progress bar, next lesson or finish date, and the Continue/Review button. */
import { useTranslation } from "react-i18next";
import { coursePath } from "../../app/shell";
import { formatDayMonthYear, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { ButtonLink, Thumb } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import styles from "./CourseRow.module.css";
import type { MyCourseData } from "./useMyCourses";

export function CourseRow({ course }: { course: MyCourseData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const title = useLocalized(course.title);
  const trainer = useLocalized(course.trainer.name);
  const nextTitle = useLocalized(course.next_lesson?.title ?? { ar: "", en: "" });
  const completedAt = course.completed_at;
  const next = course.next_lesson;
  const continuing = completedAt === null && next !== null;

  const meta = continuing
    ? t("my-courses:row.inProgress", { trainer, position: next.position, count: course.lesson_count })
    : t("my-courses:row.completed", { trainer, finished: course.finished_count, count: course.lesson_count });
  const note = continuing
    ? t("my-courses:row.next", { title: nextTitle, minutes: next.minutes })
    : completedAt
      ? t("my-courses:row.finishedOn", {
          date: formatDayMonthYear(toDate(Date.parse(completedAt)), lang, zone),
        })
      : t("my-courses:row.allDone");

  return (
    <li className={styles.row}>
      <span className={styles.cover}>
        <Thumb coverUrl={course.cover_url} height={64} decorative />
      </span>
      <div className={styles.body}>
        <strong className={styles.title}>{title}</strong>
        <span className={styles.meta}>{meta}</span>
        <div
          role="progressbar"
          aria-label={title}
          aria-valuenow={course.percent}
          aria-valuemin={0}
          aria-valuemax={100}
          className={styles.track}
        >
          <div
            className={completedAt ? styles.fillDone : styles.fill}
            style={{ inlineSize: `${course.percent}%` }}
          />
        </div>
        <span className={styles.note}>{note}</span>
      </div>
      {continuing ? (
        <ButtonLink to={`${coursePath(course.slug)}?lesson=${next.position}`}>
          {t("my-courses:row.continue")}
        </ButtonLink>
      ) : (
        <ButtonLink variant="secondary" to={coursePath(course.slug)}>
          {t("my-courses:row.review")}
        </ButtonLink>
      )}
    </li>
  );
}

