/** O02 Path students: group tiles, name search, the students table with a pager and the chosen student's panel. */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { useViewer, usePageTitle } from "../../app/shell";
import { EmptyState, ErrorState, LoadingState } from "../../design-system";
import { OwnerPanelPage } from "../owner-panel/OwnerPanelPage";
import { useOwnerPaths } from "../owner-panel/useOwnerPaths";
import { GroupTiles } from "./GroupTiles";
import { Pager } from "./Pager";
import { StudentPanel } from "./StudentPanel";
import { StudentsHeader } from "./StudentsHeader";
import styles from "./StudentsPage.module.css";
import { StudentsTable, StudentsTableSkeleton } from "./StudentsTable";
import { groupParam, pageParam, queryParam, studentParam } from "./studentsAddress";
import { PAGE_SIZE, useStudent, useStudents, type StudentGroup } from "./useStudents";

const SEARCH_DELAY_MS = 300;

type Edit = (next: URLSearchParams) => void;

/** The student whose panel is open: the `?student=` one, unless it is a student of this path that the list does not show; then the first row. */
function useOpenStudent(slug: string, chosen: number | null, rowIds: number[] | null) {
  const inList = chosen !== null && rowIds !== null && rowIds.includes(chosen);
  const probe = useStudent(slug, chosen !== null && rowIds !== null && !inList ? chosen : null);
  const keepChosen = chosen !== null && !(probe.isSuccess && !inList);
  const openId = keepChosen ? chosen : (rowIds?.[0] ?? null);
  return { openId, query: useStudent(slug, openId) };
}

function StudentsFor({ slug }: { slug: string }) {
  const { t } = useTranslation("owner-overview");
  const [params, setParams] = useSearchParams();
  const group = groupParam(params.get("group"));
  const q = queryParam(params.get("q"));
  const page = pageParam(params.get("page"));
  const chosen = studentParam(params.get("student"));
  const [typed, setTyped] = useState(q);
  const { viewer } = useViewer();
  const owned = useOwnerPaths(viewer?.panels.includes("owner") ?? false);
  const pathTitle = owned.data?.items.find((path) => path.slug === slug)?.title ?? null;

  function edit(change: Edit): void {
    const next = new URLSearchParams(params);
    change(next);
    setParams(next, { replace: true, preventScrollReset: true });
  }

  // A search typed in the box is applied to the address after a short pause; a new search starts at page 1.
  useEffect(() => {
    const trimmed = typed.trim();
    if (trimmed === q) return;
    const timer = window.setTimeout(() => {
      setParams(
        (previous) => {
          const next = new URLSearchParams(previous);
          if (trimmed) next.set("q", trimmed);
          else next.delete("q");
          next.delete("page");
          return next;
        },
        { replace: true, preventScrollReset: true },
      );
    }, SEARCH_DELAY_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [typed, q, setParams]);

  const students = useStudents(slug, { group, q, page });
  const rows = students.data?.items ?? null;
  const open = useOpenStudent(slug, chosen, rows?.map((row) => row.student_id) ?? null);
  const counts = students.data?.counts ?? null;

  function chooseGroup(next: StudentGroup): void {
    edit((copy) => {
      if (next === "all") copy.delete("group");
      else copy.set("group", next);
      copy.delete("page");
      copy.delete("student");
    });
  }

  function choosePage(next: number): void {
    edit((copy) => {
      if (next <= 1) copy.delete("page");
      else copy.set("page", String(next));
    });
  }

  function chooseStudent(id: number): void {
    edit((copy) => {
      copy.set("student", String(id));
    });
  }

  function clearFilters(): void {
    setTyped("");
    edit((copy) => {
      copy.delete("q");
      copy.delete("group");
      copy.delete("page");
    });
  }

  const noStudentsAtAll = counts !== null && counts.all === 0;
  return (
    <div className={styles.page}>
      <StudentsHeader pathTitle={pathTitle} total={counts?.all ?? null} search={typed} onSearch={setTyped} />
      {noStudentsAtAll ? (
        <EmptyState illustration="trail" title={t("students.none.title")} body={t("students.none.body")} />
      ) : (
        <>
          <GroupTiles group={group} counts={counts} onGroup={chooseGroup} />
          <div className={styles.columns}>
            <section aria-labelledby="students-list" aria-busy={students.isPlaceholderData} className={styles.card}>
              <h2 id="students-list" className="visually-hidden">
                {t("students.list")}
              </h2>
              {students.isPending ? (
                <>
                  <StudentsTableSkeleton />
                  <LoadingState label={t("students.loading")} />
                </>
              ) : null}
              {students.isError && !students.data ? (
                <ErrorState title={t("students.error.title")} body={t("students.error.body")} onRetry={() => void students.refetch()} />
              ) : null}
              {rows && rows.length === 0 ? (
                <div className={styles.empty}>
                  <p className={styles.emptyText}>{t("students.empty")}</p>
                  <button type="button" className={styles.clear} onClick={clearFilters}>
                    {t("students.clear")}
                  </button>
                </div>
              ) : null}
              {students.data && rows && rows.length > 0 ? (
                <div className={students.isPlaceholderData ? styles.stale : undefined}>
                  <p className={styles.order}>{t("students.order")}</p>
                  <StudentsTable rows={rows} selectedId={open.openId} onSelect={chooseStudent} />
                  <Pager page={page} pageSize={PAGE_SIZE} total={students.data.total} onPage={choosePage} />
                </div>
              ) : null}
            </section>
            {open.openId !== null ? <StudentPanel query={open.query} /> : null}
          </div>
        </>
      )}
    </div>
  );
}

export function StudentsPage() {
  const { t } = useTranslation("owner-overview");
  usePageTitle(t("students.title"));
  return (
    <OwnerPanelPage active="students" back={{ to: "/owner", label: t("students.back") }} crumb={t("students.title")}>
      {(slug) => <StudentsFor key={slug} slug={slug} />}
    </OwnerPanelPage>
  );
}

