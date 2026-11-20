/** The public Courses page (P04): trainer-made courses as cards, filtered by roadmap through `?path=`. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import {
  Alert,
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { CourseCard } from "./CourseCard";
import { CourseFilter } from "./CourseFilter";
import styles from "./CoursesPage.module.css";
import { useCourseCards } from "./useCourseCards";

export function CoursesPage() {
  const { t } = useTranslation();
  usePageTitle(t("courses:pageTitle"));
  const [params, setParams] = useSearchParams();
  const pathSlug = params.get("path");
  const choose = (slug: string | null) => {
    setParams(slug ? { path: slug } : {});
  };

  return (
    <SiteLayout
      active="courses"
      back={{ to: HOME_PATH, label: t("app:back.home") }}
      crumb={t("courses:crumb")}
    >
      <div className={styles.page}>
        <div className={styles.intro}>
          <h1 className={styles.title}>{t("courses:title")}</h1>
          <p className={styles.lead}>{t("courses:intro")}</p>
        </div>
        <CourseFilter value={pathSlug} onChange={choose} />
        <Catalogue pathSlug={pathSlug} />
      </div>
    </SiteLayout>
  );
}

/** The cards and their loading, error, empty and "show more" states. */
function Catalogue({ pathSlug }: { pathSlug: string | null }) {
  const { t } = useTranslation();
  const query = useCourseCards(pathSlug);

  if (query.isPending) return <LoadingState label={t("courses:loading")} />;
  if (query.isError && !query.data) {
    return (
      <ErrorState
        title={t("courses:error.title")}
        body={t("courses:error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const courses = query.data?.pages.flatMap((page) => page.items) ?? [];
  if (courses.length === 0) {
    return (
      <EmptyState
        illustration="trail"
        title={t("courses:empty.title")}
        body={t("courses:empty.body")}
      />
    );
  }

  return (
    <>
      <ul className={styles.grid} aria-label={t("courses:list")}>
        {courses.map((course) => (
          <li key={course.slug}>
            <CourseCard course={course} />
          </li>
        ))}
      </ul>
      {query.isFetchNextPageError ? (
        <Alert
          tone="error"
          title={t("courses:moreError")}
          action={
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void query.fetchNextPage()}
            >
              {t("design-system:retry")}
            </Button>
          }
        />
      ) : null}
      {query.hasNextPage && !query.isFetchNextPageError ? (
        <div className={styles.more}>
          <Button
            variant="secondary"
            aria-busy={query.isFetchingNextPage}
            disabled={query.isFetchingNextPage}
            onClick={() => void query.fetchNextPage()}
          >
            {t("courses:more")}
          </Button>
        </div>
      ) : null}
    </>
  );
}
