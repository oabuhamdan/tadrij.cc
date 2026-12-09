/** "Recent calls": the audit of what models did with their tokens, newest first, filterable, with "Show more" paging. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  Alert,
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import styles from "./AiPathsPage.module.css";
import { CallRow } from "./CallRow";
import { CallsFilters } from "./CallsFilters";
import { type AiCallFilters, useAiCalls } from "./useAiCalls";

/** The block: filters, then loading, error with retry, empty (or no match), rows and "Show more". */
export function CallsBlock() {
  const { t } = useTranslation("ai-paths");
  const [filters, setFilters] = useState<AiCallFilters>({});
  const query = useAiCalls(true, filters);
  const calls = query.data?.pages.flatMap((page) => page.items) ?? [];
  const filtered = Object.values(filters).some((value) => value !== undefined);
  const emptyKey = filtered ? "calls.emptyFiltered" : "calls.empty";

  return (
    <section className={styles.card} aria-labelledby="ai-calls">
      <h2 id="ai-calls" className={styles.heading}>
        {t("calls.title")}
      </h2>
      <CallsFilters filters={filters} onChange={setFilters} />
      {query.isError && !query.data ? (
        <ErrorState
          title={t("calls.error.title")}
          body={t("calls.error.body")}
          onRetry={() => void query.refetch()}
        />
      ) : !query.data ? (
        <LoadingState />
      ) : calls.length === 0 ? (
        <EmptyState
          title={t(`${emptyKey}.title`)}
          body={t(`${emptyKey}.body`)}
          headingLevel={3}
        />
      ) : (
        <ul className={styles.tokenList}>
          {calls.map((call) => (
            <CallRow key={call.id} call={call} />
          ))}
        </ul>
      )}
      {query.isFetchNextPageError ? (
        <Alert tone="error" title={t("calls.moreError")} />
      ) : null}
      {query.hasNextPage ? (
        <div className={styles.actions}>
          <Button
            variant="secondary"
            aria-busy={query.isFetchingNextPage}
            disabled={query.isFetchingNextPage}
            onClick={() => void query.fetchNextPage()}
          >
            {t("calls.more")}
          </Button>
        </div>
      ) : null}
    </section>
  );
}
