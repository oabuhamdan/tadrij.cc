/**
 * S06 My contributions (student panel): status tabs with counts, my suggestions with the owner's
 * note, resend after changes were asked, and the new-suggestion dialog. The tab lives in `?status=`.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { Button, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { PANEL_PATHS, PanelLayout, usePageTitle } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import { ContributeDialog } from "./ContributeDialog";
import { ContributionTabs, type TabCounts } from "./ContributionTabs";
import { MyContributionRow } from "./MyContributionRow";
import styles from "./MyContributionsPage.module.css";
import { parseTab, type Tab } from "./statusGroup";
import { useMyContributions } from "./useMyContributions";

export function MyContributionsPage() {
  const { t } = useTranslation("contributions");
  const { lang } = useLanguage();
  usePageTitle(t("my.title"));
  const [params, setParams] = useSearchParams();
  const tab = parseTab(params.get("status"));
  const [dialogOpen, setDialogOpen] = useState(false);
  const list = useMyContributions(tab);
  const pages = list.data?.pages ?? [];
  const rows = pages.flatMap((page) => page.items);
  const latest = pages.at(-1)?.counts;
  const counts: TabCounts | null = latest
    ? { all: latest.all, in_review: latest.in_review, accepted: latest.accepted, changes_requested: latest.changes_requested }
    : null;

  function pick(next: Tab): void {
    setParams(next === "all" ? {} : { status: next }, { replace: true });
  }

  const openDialog = (
    <Button
      size="md"
      onClick={() => {
        setDialogOpen(true);
      }}
    >
      {t("my.new")}
    </Button>
  );

  return (
    <PanelLayout panel="student" active="contrib" back={{ to: PANEL_PATHS.student.overview, label: t("my.backLabel") }} crumb={t("my.crumb")}>
      <div className={styles.page}>
        <div className={styles.top}>
          <div className={styles.intro}>
            <h1 className={styles.title}>{t("my.title")}</h1>
            <p className={styles.lead}>{t("my.intro")}</p>
          </div>
          {openDialog}
        </div>
        <ContributionTabs selected={tab} counts={counts} onSelect={pick} />
        {list.isPending ? (
          <LoadingState label={t("my.loading")} />
        ) : list.isError ? (
          <ErrorState title={t("my.error.title")} body={t("my.error.body")} onRetry={() => void list.refetch()} />
        ) : rows.length === 0 ? (
          <EmptyState title={t(`my.empty.${tab}.title`)} body={t(`my.empty.${tab}.body`)} illustration="trail" primaryAction={openDialog} />
        ) : (
          <>
            <ul className={styles.list}>
              {rows.map((row) => (
                <MyContributionRow key={row.id} contribution={row} ownerName={row.path.owner_name?.[lang] ?? null} />
              ))}
            </ul>
            {list.hasNextPage ? (
              <Button variant="secondary" size="md" onClick={() => void list.fetchNextPage()} aria-disabled={list.isFetchingNextPage || undefined}>
                {list.isFetchingNextPage ? t("my.loadingMore") : t("my.showMore")}
              </Button>
            ) : null}
          </>
        )}
      </div>
      <ContributeDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
        }}
      />
    </PanelLayout>
  );
}
