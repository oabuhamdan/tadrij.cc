/** One section of S05 (heading, list, "Load more") with the skeleton, error-with-retry and empty states every data view needs. */
import type {
  UseInfiniteQueryResult,
  InfiniteData,
} from "@tanstack/react-query";
import type { ReactNode } from "react";
import {
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { useTranslation } from "react-i18next";
import styles from "./MyLivePage.module.css";
import type { MyLiveSessionData } from "./useMyLive";

interface LiveSectionProps {
  /** Strings key under `my-live:` for the heading, empty and error texts. */
  name: "registered" | "recordings";
  query: UseInfiniteQueryResult<
    InfiniteData<{ items: MyLiveSessionData[]; total: number }>
  >;
  renderItem: (session: MyLiveSessionData) => ReactNode;
  /** The empty state's action. */
  action: ReactNode;
}

export function LiveSection({
  name,
  query,
  renderItem,
  action,
}: LiveSectionProps) {
  const { t } = useTranslation();
  const headingId = `my-live-${name}`;
  const items = query.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <section className={styles.section} aria-labelledby={headingId}>
      <h2 id={headingId} className={styles.sectionTitle}>
        {t(`my-live:${name}.title`)}
      </h2>
      {query.isError ? (
        <ErrorState
          title={t("my-live:error.title")}
          body={t("my-live:error.body")}
          onRetry={() => void query.refetch()}
        />
      ) : !query.data ? (
        <LoadingState label={t(`my-live:${name}.loading`)} />
      ) : items.length === 0 ? (
        <EmptyState
          title={t(`my-live:${name}.empty.title`)}
          body={t(`my-live:${name}.empty.body`)}
          primaryAction={action}
        />
      ) : (
        <>
          <ul className={styles.list}>{items.map(renderItem)}</ul>
          {query.hasNextPage ? (
            <div className={styles.more}>
              <Button
                variant="secondary"
                disabled={query.isFetchingNextPage}
                onClick={() => void query.fetchNextPage()}
              >
                {t("my-live:more")}
              </Button>
            </div>
          ) : null}
        </>
      )}
    </section>
  );
}
