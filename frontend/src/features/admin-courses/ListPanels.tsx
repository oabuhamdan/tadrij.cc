/** The two tab panels (A04): the course list and the live list, each with loading, empty, error and "Show more". */
import { Fragment, type ReactNode } from "react";
import type { UseInfiniteQueryResult } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Button, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { CourseRow } from "./CourseRow";
import { LiveRow } from "./LiveRow";
import styles from "./Rows.module.css";
import type { AdminCourse, AdminCoursePage } from "./useAdminCourses";
import type { AdminLive } from "./useAdminLive";

interface PagedQuery<Page> extends Pick<UseInfiniteQueryResult<{ pages: Page[] }>, "data" | "isPending" | "isError" | "refetch"> {
  hasNextPage: boolean;
  isFetchingNextPage: boolean;
  fetchNextPage: () => unknown;
}

interface PanelProps<Row, Page> {
  query: PagedQuery<Page>;
  rows: (page: Page) => Row[];
  render: (row: Row) => ReactNode;
  keyOf: (row: Row) => string;
  kind: "courses" | "lives";
}

/** One panel body for either list; `kind` picks the strings. */
function Panel<Row, Page>({ query, rows, render, keyOf, kind }: PanelProps<Row, Page>) {
  const { t } = useTranslation("admin-courses");
  if (query.isPending) return <LoadingState label={t(`${kind}.loading`)} />;
  if (query.isError && !query.data) {
    return (
      <ErrorState
        headingLevel={3}
        title={t(`${kind}.error.title`)}
        body={t("error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const items = query.data?.pages.flatMap(rows) ?? [];
  if (items.length === 0) {
    return <EmptyState headingLevel={3} title={t(`${kind}.empty.title`)} body={t(`${kind}.empty.body`)} />;
  }
  return (
    <>
      <ul className={styles.list}>
        {items.map((row) => (
          <Fragment key={keyOf(row)}>{render(row)}</Fragment>
        ))}
      </ul>
      {query.hasNextPage ? (
        <div className={styles.more}>
          <Button
            variant="secondary"
            size="md"
            disabled={query.isFetchingNextPage}
            onClick={() => void query.fetchNextPage()}
          >
            {t("more")}
          </Button>
        </div>
      ) : null}
    </>
  );
}

/** The Courses tab body. */
export function CoursesPanel({ query }: { query: PagedQuery<AdminCoursePage> }) {
  return (
    <Panel<AdminCourse, AdminCoursePage>
      query={query}
      kind="courses"
      rows={(page) => page.items}
      keyOf={(row) => row.slug}
      render={(row) => <CourseRow course={row} />}
    />
  );
}

/** The Live sessions tab body. */
export function LivePanel({ query }: { query: PagedQuery<{ items: AdminLive[] }> }) {
  return (
    <Panel<AdminLive, { items: AdminLive[] }>
      query={query}
      kind="lives"
      rows={(page) => page.items}
      keyOf={(row) => row.slug}
      render={(row) => <LiveRow session={row} />}
    />
  );
}
