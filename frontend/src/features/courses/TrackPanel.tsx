/** The side card's tracking part: sign-in link for a visitor, the Track button, or progress once tracked. */
import { useTranslation } from "react-i18next";
import { PANEL_PATHS } from "../../app/shell";
import { Alert, Button, ButtonLink } from "../../design-system";
import { LessonProgress } from "./LessonProgress";
import styles from "./TrackPanel.module.css";
import type { CourseProgressData } from "./useCourseProgress";
import { useTrackCourse } from "./useCourseProgress";

/** The student's progress query as the panel needs it. */
export interface ProgressState {
  isPending: boolean;
  isError: boolean;
  data: CourseProgressData | undefined;
  refetch: () => void;
}

interface TrackPanelProps {
  slug: string;
  courseTitle: string;
  /** "loading" before the viewer is known; `null` progress for a visitor. */
  viewer: "loading" | "visitor" | "student";
  progress: ProgressState;
  signInTo: string;
}

export function TrackPanel({
  slug,
  courseTitle,
  viewer,
  progress,
  signInTo,
}: TrackPanelProps) {
  const { t } = useTranslation();
  if (viewer === "loading") return null;
  if (viewer === "visitor") {
    return (
      <>
        <ButtonLink to={signInTo}>{t("courses:course.track")}</ButtonLink>
        <span className={styles.hint}>{t("courses:course.trackHint")}</span>
      </>
    );
  }
  if (progress.isPending)
    return <div className={styles.skeleton} aria-hidden="true" />;
  if (progress.isError || !progress.data) {
    return (
      <Alert
        tone="error"
        title={t("courses:course.progressError")}
        action={
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              progress.refetch();
            }}
          >
            {t("courses:course.retry")}
          </Button>
        }
      />
    );
  }
  if (!progress.data.tracking) return <TrackButton slug={slug} />;
  return (
    <>
      <strong className={styles.tracking}>
        {t("courses:course.tracking")}
      </strong>
      <LessonProgress
        courseTitle={courseTitle}
        done={progress.data.finished_count}
        total={progress.data.lesson_count}
      />
      <ButtonLink to={PANEL_PATHS.student.courses} variant="secondary">
        {t("courses:course.goToMyCourses")}
      </ButtonLink>
    </>
  );
}

/** "Track this course": disabled while pending; a failure shows an inline error and the button stays usable. */
function TrackButton({ slug }: { slug: string }) {
  const { t } = useTranslation();
  const mutation = useTrackCourse(slug);
  return (
    <>
      <Button
        disabled={mutation.isPending}
        onClick={() => {
          mutation.mutate();
        }}
      >
        {t("courses:course.track")}
      </Button>
      {mutation.isError ? (
        <Alert tone="error" title={t("courses:course.trackError")} />
      ) : null}
      <span className={styles.hint}>{t("courses:course.trackHint")}</span>
    </>
  );
}
