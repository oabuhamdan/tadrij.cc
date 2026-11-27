/**
 * S04: the student's courses `/my/courses` in the student panel. Two tabs (`?tab=in_progress|completed`)
 * with the server's counts, a row per tracked course, "Load more", and skeleton, error and empty states.
 */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, PANEL_PATHS, PUBLIC_PATHS, useViewer, usePageTitle } from "../../app/shell";
import { Button, ButtonLink, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { CourseRow } from "./CourseRow";
import { CourseTabs, PANEL_ID } from "./CourseTabs";
import styles from "./MyCoursesPage.module.css";
import { useStudentBadges } from "../my-live/useStudentBadges";
import { useMyCourses, type CourseStatus } from "./useMyCourses";

/** The tab the address names; an unknown value reads as "in progress". */
function tabOf(param: string | null): CourseStatus {
  return param === "completed" ? "completed" : "in_progress";
}

export function MyCoursesPage() {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const [params, setParams] = useSearchParams();
  const tab = tabOf(params.get("tab"));
  const query = useMyCourses(tab, viewer?.panels.includes("student") ?? false);
  const badges = useStudentBadges();
  const first = query.data?.pages[0];
  usePageTitle(t("my-courses:title"));

  return (
    <PanelLayout
      panel="student"
      active="courses"
      back={{ to: PANEL_PATHS.student.overview, label: t("my-courses:back") }}
      crumb={t("my-courses:title")}
      badges={badges}
    >
      <div className={styles.page}>
        <div className={styles.head}>
          <div className={styles.heading}>
            <h1 className={styles.title}>{t("my-courses:title")}</h1>
            <p className={styles.intro}>{t("my-courses:intro")}</p>
          </div>
          <ButtonLink variant="secondary" to={PUBLIC_PATHS.courses}>
            {t("my-courses:browse")}
          </ButtonLink>
        </div>
        <CourseTabs
          value={tab}
          counts={first?.counts}
          onChange={(next) => {
            setParams({ tab: next }, { replace: true });
          }}
        />
        <div id={PANEL_ID} role="tabpanel" aria-labelledby={`my-courses-tab-${tab}`}>
          {query.isError ? (
            <ErrorState
              title={t("my-courses:error.title")}
              body={t("my-courses:error.body")}
              onRetry={() => void query.refetch()}
            />
          ) : !query.data ? (
            <LoadingState label={t("my-courses:loading")} />
          ) : first && first.total === 0 ? (
            <EmptyState
              title={t(`my-courses:empty.${tab}.title`)}
              body={t(`my-courses:empty.${tab}.body`)}
              primaryAction={
                <ButtonLink to={PUBLIC_PATHS.courses}>{t("my-courses:empty.action")}</ButtonLink>
              }
            />
          ) : (
            <>
              <ul className={styles.list} aria-label={t(`my-courses:tabs.${tab}`)}>
                {query.data.pages
                  .flatMap((page) => page.items)
                  .map((course) => (
                    <CourseRow key={course.slug} course={course} />
                  ))}
              </ul>
              {query.hasNextPage ? (
                <div className={styles.more}>
                  <Button
                    variant="secondary"
                    disabled={query.isFetchingNextPage}
                    onClick={() => void query.fetchNextPage()}
                  >
                    {t("my-courses:more")}
                  </Button>
                </div>
              ) : null}
            </>
          )}
        </div>
      </div>
    </PanelLayout>
  );
}
