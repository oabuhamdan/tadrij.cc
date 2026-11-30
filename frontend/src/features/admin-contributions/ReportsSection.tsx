/** "Reports on published contributions" (A05): heading, open count, one row per report, with loading, empty and error states. */
import { useTranslation } from "react-i18next";
import { EmptyState, ErrorState, LoadingState } from "../../design-system";
import { ReportRow } from "./ReportRow";
import styles from "./ReportsSection.module.css";
import { useAdminReports } from "./useAdminReports";

export function ReportsSection({ enabled }: { enabled: boolean }) {
  const { t } = useTranslation("admin-contributions");
  const query = useAdminReports(enabled);
  return (
    <section className={styles.section} aria-labelledby="reports-title">
      <div className={styles.head}>
        <h2 id="reports-title" className={styles.title}>
          {t("reports.title")}
        </h2>
        {query.data ? <span className={styles.open}>{t("reports.open", { count: query.data.open })}</span> : null}
      </div>
      <Body query={query} />
    </section>
  );
}

function Body({ query }: { query: ReturnType<typeof useAdminReports> }) {
  const { t } = useTranslation("admin-contributions");
  if (query.isPending) return <LoadingState label={t("reports.loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        headingLevel={3}
        title={t("reports.error.title")}
        body={t("reports.error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (query.data.items.length === 0) {
    return <EmptyState headingLevel={3} title={t("reports.empty.title")} body={t("reports.empty.body")} />;
  }
  return (
    <ul className={styles.list}>
      {query.data.items.map((report) => (
        <ReportRow key={report.id} report={report} />
      ))}
    </ul>
  );
}
