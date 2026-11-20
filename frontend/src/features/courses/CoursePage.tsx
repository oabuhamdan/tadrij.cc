/** The public course page (P05): player, selected lesson, about text, "part of" chips, side card and lesson list. */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useParams, useSearchParams } from "react-router";
import { ApiError } from "../../api/ApiError";
import {
  ACCOUNT_PATHS,
  coursePath,
  PUBLIC_PATHS,
  SiteLayout,
  usePageTitle,
  useViewer,
} from "../../app/shell";
import {
  ButtonLink,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { FinishedToggle } from "./FinishedToggle";
import { CoursePlayer } from "./CoursePlayer";
import { formatCourseSize } from "./courseSize";
import { formatLessonLength, selectedPosition } from "./courseTime";
import styles from "./CoursePage.module.css";
import { LessonList } from "./LessonList";
import { PartOfChips } from "./PartOfChips";
import { SideCard } from "./SideCard";
import { useCourse, type CourseDetailData } from "./useCourse";
import { useCourseProgress } from "./useCourseProgress";

export function CoursePage() {
  const { t } = useTranslation();
  const { slug = "" } = useParams();
  const query = useCourse(slug);
  const back = { to: PUBLIC_PATHS.courses, label: t("courses:crumb") };

  if (
    query.isError &&
    query.error instanceof ApiError &&
    query.error.status === 404
  ) {
    return (
      <SiteLayout
        active="courses"
        back={back}
        crumb={t("courses:course.notFound.crumb")}
      >
        <NotFound />
      </SiteLayout>
    );
  }
  if (query.isError) {
    return (
      <SiteLayout active="courses" back={back} crumb={t("courses:crumb")}>
        <div className={styles.state}>
          <ErrorState
            title={t("courses:course.error.title")}
            body={t("courses:course.error.body")}
            onRetry={() => void query.refetch()}
          />
        </div>
      </SiteLayout>
    );
  }
  if (query.isPending) {
    return (
      <SiteLayout active="courses" back={back} crumb={t("courses:crumb")}>
        <div className={styles.state}>
          <LoadingState label={t("courses:course.loading")} />
        </div>
      </SiteLayout>
    );
  }
  return <CourseView course={query.data} />;
}

function NotFound() {
  const { t } = useTranslation();
  usePageTitle(t("courses:course.notFound.title"));
  return (
    <div className={styles.state}>
      <EmptyState
        illustration="trail"
        headingLevel={1}
        title={t("courses:course.notFound.title")}
        body={t("courses:course.notFound.body")}
        primaryAction={
          <ButtonLink to={PUBLIC_PATHS.courses}>
            {t("courses:course.notFound.action")}
          </ButtonLink>
        }
      />
    </div>
  );
}

/** A loaded course: the selected lesson lives in `?lesson=` and changing it is a replace-navigation. */
function CourseView({ course }: { course: CourseDetailData }) {
  const { t } = useTranslation();
  const title = useLocalized(course.title);
  const about = useLocalized(course.about);
  usePageTitle(title);
  const [params, setParams] = useSearchParams();
  const { viewer } = useViewer();
  const progress = useCourseProgress(course.slug, viewer !== null);
  const tracked = progress.data?.tracking ? progress.data : undefined;
  const position = selectedPosition(
    params.get("lesson"),
    course.lessons.length,
    tracked?.next_position ?? 1,
  );
  // Pin the default lesson into the URL once progress is known, so finishing it does not move the page on.
  const lessonParam = params.get("lesson");
  const hasLessonParam =
    selectedPosition(lessonParam, course.lessons.length, 0) > 0;
  const progressKnown = progress.data !== undefined;
  useEffect(() => {
    if (progressKnown && !hasLessonParam) {
      setParams({ lesson: String(position) }, { replace: true });
    }
  }, [progressKnown, hasLessonParam, position, setParams]);
  const lesson = course.lessons[position - 1] ?? course.lessons[0];
  const lessonTitle = useLocalized(lesson?.title ?? { ar: "", en: "" });
  const nextPath = `${coursePath(course.slug)}${position > 1 ? `?lesson=${position}` : ""}`;

  return (
    <SiteLayout
      active="courses"
      back={{ to: PUBLIC_PATHS.courses, label: t("courses:crumb") }}
      crumb={title}
    >
      <div className={styles.page}>
        <div className={styles.main}>
          {lesson ? (
            <>
              <CoursePlayer
                key={lesson.position}
                coverKind={course.cover_kind}
                lessonTitle={lessonTitle}
                videoUrl={lesson.video_url}
                length={formatLessonLength(lesson.duration_seconds)}
              />
              <div className={styles.heading}>
                <span className={styles.counter}>
                  {t("courses:course.lessonOf", {
                    n: lesson.position,
                    total: course.lessons.length,
                  })}
                </span>
                <h1 className={styles.title}>{lessonTitle}</h1>
                {tracked ? (
                  <FinishedToggle
                    slug={course.slug}
                    position={lesson.position}
                    progress={tracked}
                  />
                ) : null}
              </div>
            </>
          ) : null}
          <section className={styles.about} aria-labelledby="course-about">
            <h2 id="course-about" className={styles.aboutTitle}>
              {t("courses:course.about")}
            </h2>
            <p className={styles.aboutText}>{about}</p>
            <PartOfChips parts={course.parts} />
          </section>
        </div>
        <aside className={styles.aside}>
          <SideCard
            course={course}
            size={`${formatCourseSize(t, course.lesson_count, course.duration_minutes)} · ${t("courses:course.free")}`}
            signInTo={`${ACCOUNT_PATHS.signIn}?next=${encodeURIComponent(nextPath)}`}
            progress={progress}
          />
          <LessonList
            lessons={course.lessons}
            selected={position}
            finished={tracked?.finished_positions ?? []}
            onPick={(next) => {
              setParams({ lesson: String(next) }, { replace: true });
            }}
          />
        </aside>
      </div>
    </SiteLayout>
  );
}
