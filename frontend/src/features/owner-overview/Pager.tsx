/** O02 pager: previous and next with "Showing a to b of N". */
import { useTranslation } from "react-i18next";
import { Button, ChevronBack } from "../../design-system";
import { formatCount } from "./numberFormat";
import styles from "./Pager.module.css";

interface PagerProps {
  page: number;
  pageSize: number;
  total: number;
  onPage: (page: number) => void;
}

export function Pager({ page, pageSize, total, onPage }: PagerProps) {
  const { t } = useTranslation("owner-overview");
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);
  const last = Math.max(1, Math.ceil(total / pageSize));
  return (
    <nav aria-label={t("students.pager.label")} className={styles.pager}>
      <span className={styles.range} aria-live="polite">
        {t("students.pager.range", { from: formatCount(from), to: formatCount(to), total: formatCount(total) })}
      </span>
      <span className={styles.buttons}>
        <Button
          size="sm"
          variant="secondary"
          icon={<ChevronBack size={16} />}
          disabled={page <= 1}
          onClick={() => {
            onPage(page - 1);
          }}
        >
          {t("students.pager.previous")}
        </Button>
        <Button
          size="sm"
          variant="secondary"
          arrow
          disabled={page >= last}
          onClick={() => {
            onPage(page + 1);
          }}
        >
          {t("students.pager.next")}
        </Button>
      </span>
    </nav>
  );
}
