/** Under the lesson title of a tracked course: "Mark as finished" / "Finished, undo" for the selected lesson. */
import { useTranslation } from "react-i18next";
import { Alert, Button, CheckIcon } from "../../design-system";
import styles from "./FinishedToggle.module.css";
import {
  useSetLessonFinished,
  type CourseProgressData,
} from "./useCourseProgress";

interface FinishedToggleProps {
  slug: string;
  position: number;
  progress: CourseProgressData;
}

export function FinishedToggle({
  slug,
  position,
  progress,
}: FinishedToggleProps) {
  const { t } = useTranslation();
  const mutation = useSetLessonFinished(slug);
  const finished = progress.finished_positions.includes(position);
  return (
    <div className={styles.wrap}>
      <Button
        variant={finished ? "secondary" : "primary"}
        size="sm"
        icon={finished ? <CheckIcon /> : undefined}
        disabled={mutation.isPending}
        onClick={() => {
          mutation.mutate({ position, finished: !finished });
        }}
      >
        {finished
          ? t("courses:course.finishedUndo")
          : t("courses:course.markFinished")}
      </Button>
      {mutation.isError ? (
        <Alert tone="error" title={t("courses:course.finishError")} />
      ) : null}
    </div>
  );
}
