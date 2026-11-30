/** Paths and owners (A03) in the admin panel: one card per path, "+ New path", settings per card. */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { PanelLayout, useViewer, usePageTitle } from "../../app/shell";
import { Button, EmptyState, ErrorState, LoadingState } from "../../design-system";
import styles from "./AdminPathsPage.module.css";
import { ManageFieldsDialog } from "../admin-fields/ManageFieldsDialog";
import { CreatePathDialog } from "./CreatePathDialog";
import { PathCard } from "./PathCard";
import { useAdminPaths } from "./useAdminPaths";

/** The page: admin shell around the list. */
export function AdminPathsPage() {
  const { t } = useTranslation("admin-paths");
  usePageTitle(t("page.title"));
  return (
    <PanelLayout panel="admin" active="paths" back={{ to: "/admin", label: t("page.back") }} crumb={t("page.title")}>
      <Paths />
    </PanelLayout>
  );
}

/** The panel guard stands in front for everyone else; this keeps the request from running before the viewer is known. */
function Paths() {
  const { t } = useTranslation("admin-paths");
  const { t: tf } = useTranslation("admin-fields");
  const { viewer } = useViewer();
  const isAdmin = viewer?.panels.includes("admin") === true;
  const query = useAdminPaths(isAdmin);
  const [creating, setCreating] = useState(false);
  const [managing, setManaging] = useState(false);
  const [created, setCreated] = useState<string | null>(null);
  const rows = query.data?.pages.flatMap((page) => page.items) ?? [];
  const { hasNextPage, isFetchingNextPage, fetchNextPage } = query;
  const createdLoaded = created !== null && rows.some((row) => row.slug === created);

  // A new draft sits last; if it is on a page not loaded yet, load pages until it shows.
  useEffect(() => {
    if (created !== null && !createdLoaded && hasNextPage && !isFetchingNextPage) void fetchNextPage();
  }, [created, createdLoaded, hasNextPage, isFetchingNextPage, fetchNextPage]);

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>{t("page.title")}</h1>
          <p className={styles.lead}>{t("page.subtitle")}</p>
        </div>
        <div className={styles.buttons}>
          <Button
            size="lg"
            variant="secondary"
            onClick={() => {
              setManaging(true);
            }}
          >
            {tf("manage")}
          </Button>
          <Button
            size="lg"
            onClick={() => {
              setCreating(true);
            }}
          >
            {t("page.new")}
          </Button>
        </div>
      </div>
      <ManageFieldsDialog
        open={managing}
        onClose={() => {
          setManaging(false);
        }}
      />
      <CreatePathDialog
        open={creating}
        onClose={() => {
          setCreating(false);
        }}
        onCreated={setCreated}
      />
      {query.isPending ? <LoadingState label={t("list.loading")} /> : null}
      {query.isError && !query.data ? (
        <ErrorState title={t("list.error.title")} body={t("list.error.body")} onRetry={() => void query.refetch()} />
      ) : null}
      {query.data && rows.length === 0 ? <EmptyState title={t("list.empty.title")} body={t("list.empty.body")} /> : null}
      {rows.length > 0 ? (
        <ul className={styles.list} aria-label={t("list.label")}>
          {rows.map((row) => (
            <li key={row.slug}>
              <PathCard path={row} focused={row.slug === created} />
            </li>
          ))}
        </ul>
      ) : null}
      {query.hasNextPage ? (
        <div className={styles.more}>
          <Button variant="secondary" size="md" disabled={query.isFetchingNextPage} onClick={() => void query.fetchNextPage()}>
            {t("list.more")}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
