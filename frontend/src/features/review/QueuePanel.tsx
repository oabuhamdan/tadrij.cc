/** The queue card: tabs with counts, the rows of the chosen tab (loading, empty, error, "show more") and the key hints. */
import { useTranslation } from "react-i18next";
import { Button, ErrorState, LoadingState } from "../../design-system";
import { QUEUE_PANEL_ID, queueTabId, QueueTabs } from "./QueueTabs";
import { QueueRow } from "./QueueRow";
import styles from "./QueuePanel.module.css";
import type { QueueTab, ReviewItem } from "./reviewTypes";
import type { useReviewQueue } from "./useReviewQueue";

interface QueuePanelProps {
  tab: QueueTab;
  counts: Record<QueueTab, number>;
  list: ReturnType<typeof useReviewQueue>;
  currentId: number | null;
  onTab: (tab: QueueTab) => void;
  onOpen: (item: ReviewItem) => void;
}

export function QueuePanel({ tab, counts, list, currentId, onTab, onOpen }: QueuePanelProps) {
  const { t } = useTranslation("review");
  const rows = list.data?.pages.flatMap((page) => page.items) ?? [];

  function body() {
    if (list.isPending) return <LoadingState label={t("loading")} />;
    if (list.isError && rows.length === 0) {
      return <ErrorState title={t("error.title")} body={t("error.body")} onRetry={() => void list.refetch()} />;
    }
    if (rows.length === 0) return <p className={styles.empty}>{t("queue.empty")}</p>;
    return (
      <>
        <ul className={styles.rows}>
          {rows.map((item) => (
            <QueueRow
              key={item.id}
              item={item}
              current={tab === "waiting" && item.id === currentId}
              onOpen={
                tab === "waiting"
                  ? () => {
                      onOpen(item);
                    }
                  : null
              }
            />
          ))}
        </ul>
        {list.isFetchNextPageError ? (
          <p role="alert" className={styles.moreError}>
            {t("queue.moreError")}
          </p>
        ) : null}
        {list.hasNextPage ? (
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void list.fetchNextPage()}
            aria-disabled={list.isFetchingNextPage || undefined}
          >
            {list.isFetchingNextPage ? t("queue.loadingMore") : t("queue.showMore")}
          </Button>
        ) : null}
      </>
    );
  }

  return (
    <section className={styles.panel} aria-label={t("queue.label")}>
      <QueueTabs selected={tab} counts={counts} onSelect={onTab} />
      <div id={QUEUE_PANEL_ID} role="tabpanel" aria-labelledby={queueTabId(tab)} className={styles.content}>
        {body()}
      </div>
      <div className={styles.keys}>
        <span className={styles.key}>
          <kbd>{"J"}</kbd>
          <kbd>{"K"}</kbd>
          {t("queue.keys.move")}
        </span>
        {(["1", "2", "3", "H", "Z"] as const).map((key) => (
          <span key={key} className={styles.key}>
            <kbd>{key}</kbd>
            {t(`queue.keys.${key}`)}
          </span>
        ))}
      </div>
    </section>
  );
}
