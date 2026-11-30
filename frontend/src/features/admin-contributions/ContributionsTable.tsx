/** "All contributions" (A05): status pills kept in `?status=`, the table, a pager. Hidden rows can be restored. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { EmptyState, ErrorState, LoadingState } from "../../design-system";
import { ContribPager } from "./ContribPager";
import { ContribRowView } from "./ContribRowView";
import styles from "./ContributionsTable.module.css";
import {
  PAGE_SIZE,
  STATUS_FILTERS,
  statusParam,
  useAdminContributions,
  type StatusFilter,
} from "./useAdminContributions";

/** `?page=` as a 1-based page number. */
function pageParam(value: string | null): number {
  const page = Number(value);
  return Number.isInteger(page) && page >= 1 ? page : 1;
}

export function ContributionsTable({ enabled }: { enabled: boolean }) {
  const { t } = useTranslation("admin-contributions");
  const [params, setParams] = useSearchParams();
  const status = statusParam(params.get("status"));
  const page = pageParam(params.get("page"));
  const query = useAdminContributions(status, page, enabled);

  const update = (change: (next: URLSearchParams) => void) => {
    setParams((previous) => {
      const next = new URLSearchParams(previous);
      change(next);
      return next;
    });
  };
  const choose = (filter: StatusFilter) => {
    update((next) => {
      if (filter === "all") next.delete("status");
      else next.set("status", filter);
      next.delete("page");
    });
  };
  const goTo = (target: number) => {
    update((next) => {
      if (target <= 1) next.delete("page");
      else next.set("page", String(target));
    });
  };

  return (
    <section className={styles.section} aria-labelledby="contributions-title">
      <div className={styles.head}>
        <h2 id="contributions-title" className={styles.title}>
          {t("table.title")}
        </h2>
        <div role="group" aria-label={t("table.filterLabel")} className={styles.pills}>
          {STATUS_FILTERS.map((filter) => (
            <button
              key={filter}
              type="button"
              aria-pressed={filter === status}
              className={styles.pill}
              onClick={() => {
                choose(filter);
              }}
            >
              {t(`table.filter.${filter}`)}
            </button>
          ))}
        </div>
      </div>
      <Body query={query} onPage={goTo} page={page} />
    </section>
  );
}

function Body({
  query,
  page,
  onPage,
}: {
  query: ReturnType<typeof useAdminContributions>;
  page: number;
  onPage: (page: number) => void;
}) {
  const { t } = useTranslation("admin-contributions");
  if (query.isPending) return <LoadingState label={t("table.loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        headingLevel={3}
        title={t("table.error.title")}
        body={t("table.error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const { items, total } = query.data;
  if (items.length === 0) {
    return <EmptyState headingLevel={3} title={t("table.empty.title")} body={t("table.empty.body")} />;
  }
  return (
    <>
      {/* A scrolling region must be reachable by keyboard so the hidden columns can be scrolled to. */}
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
      <div className={styles.scroll} tabIndex={0} role="region" aria-label={t("table.title")}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">{t("table.col.title")}</th>
              <th scope="col">{t("table.col.author")}</th>
              <th scope="col">{t("table.col.where")}</th>
              <th scope="col">{t("table.col.state")}</th>
              <th scope="col">{t("table.col.date")}</th>
              <th scope="col">
                <span className={styles.visuallyHidden}>{t("table.col.actions")}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {items.map((row) => (
              <ContribRowView key={row.id} row={row} />
            ))}
          </tbody>
        </table>
      </div>
      <ContribPager page={page} pageSize={PAGE_SIZE} total={total} onPage={onPage} />
    </>
  );
}
