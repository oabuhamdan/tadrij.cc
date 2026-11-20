/** The side card: course title, trainer, size line and the tracking part (sign-in link, Track button or progress). */
import { useViewer } from "../../app/shell";
import { useLocalized } from "../../i18n/localized";
import styles from "./SideCard.module.css";
import { TrackPanel, type ProgressState } from "./TrackPanel";
import { TrainerLine } from "./TrainerLine";
import type { CourseDetailData } from "./useCourse";

interface SideCardProps {
  course: CourseDetailData;
  /** "12 lessons · 4.7 h · Free". */
  size: string;
  /** The sign-in address that returns to this course and lesson. */
  signInTo: string;
  progress: ProgressState;
}

export function SideCard({ course, size, signInTo, progress }: SideCardProps) {
  const { status, viewer } = useViewer();
  const title = useLocalized(course.title);
  const who =
    status === "loading" ? "loading" : viewer === null ? "visitor" : "student";
  return (
    <section className={styles.card} aria-label={title}>
      <strong className={styles.title}>{title}</strong>
      <TrainerLine trainer={course.trainer} />
      <span className={styles.size}>{size}</span>
      <TrackPanel
        slug={course.slug}
        courseTitle={title}
        viewer={who}
        progress={progress}
        signInTo={signInTo}
      />
    </section>
  );
}
