/** The side card: course title, trainer, size line and the "Track this course" action (visitors are sent to sign in and back). */
import { useTranslation } from "react-i18next";
import { useViewer } from "../../app/shell";
import { ButtonLink } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./SideCard.module.css";
import { TrainerLine } from "./TrainerLine";
import type { CourseDetailData } from "./useCourse";

interface SideCardProps {
  course: CourseDetailData;
  /** "12 lessons · 4.7 h · Free". */
  size: string;
  /** The sign-in address that returns to this course and lesson. */
  signInTo: string;
}

export function SideCard({ course, size, signInTo }: SideCardProps) {
  const { t } = useTranslation();
  const { status, viewer } = useViewer();
  const title = useLocalized(course.title);
  return (
    <section className={styles.card} aria-label={title}>
      <strong className={styles.title}>{title}</strong>
      <TrainerLine trainer={course.trainer} />
      <span className={styles.size}>{size}</span>
      {status === "ready" && viewer === null ? (
        <>
          <ButtonLink to={signInTo}>{t("courses:course.track")}</ButtonLink>
          <span className={styles.hint}>{t("courses:course.trackHint")}</span>
        </>
      ) : null}
    </section>
  );
}
