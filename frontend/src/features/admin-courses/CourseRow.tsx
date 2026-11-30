/** One course (A04): title, trainer, lessons, the path and topic it feeds, a state chip and the decision buttons. Text from users is rendered as text. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Button, ButtonLink, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { ChangesDialog } from "./ChangesDialog";
import styles from "./Rows.module.css";
import type { AdminCourse } from "./useAdminCourses";
import { useCourseDecision } from "./useCourseDecision";

const CHIP_CLASS = { in_review: styles.waiting, published: styles.good, draft: styles.draft } as const;

/** design note A04: "Approve and publish" and "Ask for changes" on a waiting course, "View" on a published one. */
export function CourseRow({ course }: { course: AdminCourse }) {
  const { t } = useTranslation("admin-courses");
  const { lang } = useLanguage();
  const toast = useToast();
  const decision = useCourseDecision(course.slug);
  const [asking, setAsking] = useState(false);
  const title = course.title[lang];

  const approve = () => {
    decision.mutate(
      { kind: "approve" },
      {
        onSuccess: () => {
          toast.show({ message: t("toast.approved") });
        },
        onError: (error) => {
          toast.show({ message: error instanceof ApiError && error.message ? error.message : t("failed") });
        },
      },
    );
  };

  const where = course.topic
    ? [
        `${course.topic.path_title[lang]} › ${course.topic.topic_title[lang]}`,
        course.topic.more > 0 ? t("row.moreTopics", { count: course.topic.more }) : null,
      ]
        .filter(Boolean)
        .join(" · ")
    : t("row.noTopic");

  return (
    <li className={styles.row}>
      <span className={styles.text}>
        <strong dir="auto" className={styles.title}>
          {title}
        </strong>
        <span className={styles.meta}>
          {t("row.meta", { trainer: course.trainer.name[lang], count: course.lesson_count, where })}
        </span>
        {course.status === "draft" && course.review_note ? (
          <span className={styles.note}>
            {t("row.sentBack")} <span dir="auto">{course.review_note}</span>
          </span>
        ) : null}
      </span>
      <span className={`${styles.chip} ${CHIP_CLASS[course.status]}`}>{t(`state.${course.status}`)}</span>
      {course.status === "in_review" ? (
        <>
          <Button size="md" disabled={decision.isPending} aria-label={t("row.approveNamed", { title })} onClick={approve}>
            {t("row.approve")}
          </Button>
          <Button
            size="md"
            variant="secondary"
            disabled={decision.isPending}
            aria-label={t("row.changesNamed", { title })}
            onClick={() => {
              setAsking(true);
            }}
          >
            {t("row.changes")}
          </Button>
          <ChangesDialog
            course={course}
            open={asking}
            onClose={() => {
              setAsking(false);
            }}
          />
        </>
      ) : null}
      {course.status === "published" ? (
        <ButtonLink size="md" variant="secondary" to={`/courses/${course.slug}`} aria-label={t("row.viewNamed", { title })}>
          {t("row.view")}
        </ButtonLink>
      ) : null}
    </li>
  );
}
