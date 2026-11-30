/** One report (A05): author avatar, the contribution title, where it sits, the reporter's reason, a state chip and its buttons. All user text is rendered as text. */
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Avatar, Button, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ReportRow.module.css";
import type { AdminReport } from "./useAdminReports";
import { useResolveReport, type ReportAction } from "./useReportActions";

/** design note A05: "Hide" and "Keep" on an open report, "Undo" on a resolved one. */
export function ReportRow({ report }: { report: AdminReport }) {
  const { t } = useTranslation("admin-contributions");
  const { lang } = useLanguage();
  const toast = useToast();
  const resolve = useResolveReport();
  const { contribution } = report;
  const isOpen = report.state === "open";

  const run = (action: ReportAction) => {
    resolve.mutate(
      { action, id: report.id },
      {
        onSuccess: () => {
          toast.show({ message: t(`reports.toast.${action}`) });
        },
        onError: (error) => {
          toast.show({ message: error instanceof ApiError && error.message ? error.message : t("reports.failed") });
        },
      },
    );
  };

  const title = contribution.title;
  return (
    <li className={styles.row}>
      <Avatar name={contribution.author.name} size={40} decorative />
      <span className={styles.text}>
        <strong dir="auto" className={styles.title}>
          {title}
        </strong>
        <span className={styles.where}>
          {t("reports.by", {
            author: contribution.author.name,
            path: contribution.path.title[lang],
            topic: contribution.topic.title[lang],
          })}
        </span>
        <span className={styles.reason}>
          {t("reports.reason")} <span dir="auto">{report.reason}</span>
        </span>
      </span>
      <span className={`${styles.chip} ${styles[report.state]}`}>
        {t(`reports.state.${report.state}`)}
      </span>
      {isOpen ? (
        <>
          <button
            type="button"
            className={styles.hide}
            disabled={resolve.isPending}
            aria-label={t("reports.hideNamed", { title })}
            onClick={() => {
              run("hide");
            }}
          >
            {t("reports.hide")}
          </button>
          <Button
            variant="secondary"
            size="md"
            disabled={resolve.isPending}
            aria-label={t("reports.keepNamed", { title })}
            onClick={() => {
              run("keep");
            }}
          >
            {t("reports.keep")}
          </Button>
        </>
      ) : (
        <button
          type="button"
          className={styles.undo}
          disabled={resolve.isPending}
          aria-label={t("reports.undoNamed", { title })}
          onClick={() => {
            run("reopen");
          }}
        >
          {t("reports.undo")}
        </button>
      )}
    </li>
  );
}
