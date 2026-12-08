/** "Recent calls": the audit of what models did with their tokens, newest first, with "Show more" paging. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PANEL_PATHS } from "../../app/shell/sitePaths";
import { Alert, Button, EmptyState, ErrorState, LoadingState, Tag } from "../../design-system";
import { toDate } from "../../clock/clockSource";
import { formatDateTime } from "../../clock/format";
import { useTimeZone } from "../../clock/hooks";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./AiPathsPage.module.css";
import { type AiCall, type AiCallOutcome, useAiCalls } from "./useAiCalls";

const OUTCOME_TONE: Record<AiCallOutcome, "accepted" | "level" | "soon"> = { created: "accepted", listed: "level", rejected: "soon", disabled: "soon", changed: "accepted", denied: "soon" };

/** One call; the token label and path title are user text and render as text. */
function CallRow({ call }: { call: AiCall }) {
  const { t } = useTranslation("ai-paths");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const when = formatDateTime(toDate(Date.parse(call.created_at)), lang, zone);
  return (
    <li className={styles.tokenRow}>
      <div className={styles.text}>
        <strong className={styles.name}>{t(`calls.tool.${call.tool}`)}</strong>
        <span className={styles.meta}>{when}</span>
        <span className={styles.meta}>{call.token ? t("calls.row.token", { label: call.token.label }) : t("calls.row.noToken")}</span>
        {call.path ? (
          <Link className={styles.callLink} to={`${PANEL_PATHS.owner.editor}?path=${encodeURIComponent(call.path.slug)}`}>
            {call.path.title[lang]}
          </Link>
        ) : null}
      </div>
      <Tag tone={OUTCOME_TONE[call.outcome]}>{t(`calls.outcome.${call.outcome}`)}</Tag>
    </li>
  );
}

/** The block: loading, error with retry, empty, rows and "Show more". */
export function CallsBlock() {
  const { t } = useTranslation("ai-paths");
  const query = useAiCalls(true);
  const calls = query.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <section className={styles.card} aria-labelledby="ai-calls">
      <h2 id="ai-calls" className={styles.heading}>
        {t("calls.title")}
      </h2>
      {query.isError && !query.data ? (
        <ErrorState title={t("calls.error.title")} body={t("calls.error.body")} onRetry={() => void query.refetch()} />
      ) : !query.data ? (
        <LoadingState />
      ) : calls.length === 0 ? (
        <EmptyState title={t("calls.empty.title")} body={t("calls.empty.body")} headingLevel={3} />
      ) : (
        <ul className={styles.tokenList}>
          {calls.map((call) => (
            <CallRow key={call.id} call={call} />
          ))}
        </ul>
      )}
      {query.isFetchNextPageError ? <Alert tone="error" title={t("calls.moreError")} /> : null}
      {query.hasNextPage ? (
        <div className={styles.actions}>
          <Button variant="secondary" aria-busy={query.isFetchingNextPage} disabled={query.isFetchingNextPage} onClick={() => void query.fetchNextPage()}>
            {t("calls.more")}
          </Button>
        </div>
      ) : null}
    </section>
  );
}
