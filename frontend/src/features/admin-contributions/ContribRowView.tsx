/** One table row: title, author, path and topic, a state chip (words, not colour alone), date, and Restore on hidden rows. */
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { formatDayMonthYear, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { Avatar, Button, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ContributionsTable.module.css";
import type { ContribRow } from "./useAdminContributions";
import { useRestoreContribution } from "./useRestoreContribution";

export function ContribRowView({ row }: { row: ContribRow }) {
  const { t } = useTranslation("admin-contributions");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const toast = useToast();
  const restore = useRestoreContribution();

  const run = () => {
    restore.mutate(row.id, {
      onSuccess: () => {
        toast.show({ message: t("table.restored") });
      },
      onError: (error) => {
        toast.show({ message: error instanceof ApiError && error.message ? error.message : t("table.restoreFailed") });
      },
    });
  };

  return (
    <tr>
      <td className={styles.titleCell} dir="auto">
        {row.title}
      </td>
      <td>
        <span className={styles.author}>
          <Avatar name={row.author.name} size={28} decorative />
          <span dir="auto">{row.author.name}</span>
        </span>
      </td>
      <td>{t("table.where", { path: row.path.title[lang], topic: row.topic.title[lang] })}</td>
      <td>
        <span className={`${styles.chip} ${styles[row.state]}`}>{t(`table.state.${row.state}`)}</span>
      </td>
      <td className={styles.date}>{formatDayMonthYear(toDate(Date.parse(row.date)), lang, zone)}</td>
      <td>
        {row.state === "hidden" ? (
          <Button
            variant="secondary"
            size="sm"
            disabled={restore.isPending}
            aria-label={t("table.restoreNamed", { title: row.title })}
            onClick={run}
          >
            {t("table.restore")}
          </Button>
        ) : null}
      </td>
    </tr>
  );
}
