/** Previous and next under the table with "Showing a to b of N". */
import { useTranslation } from "react-i18next";
import { intlLocale } from "../../clock";
import { Button, ChevronBack } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ContributionsTable.module.css";

interface ContribPagerProps {
  page: number;
  pageSize: number;
  total: number;
  onPage: (page: number) => void;
}

export function ContribPager({ page, pageSize, total, onPage }: ContribPagerProps) {
  const { t } = useTranslation("admin-contributions");
  const { lang } = useLanguage();
  const format = new Intl.NumberFormat(intlLocale(lang));
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);
  const last = Math.max(1, Math.ceil(total / pageSize));
  return (
    <nav aria-label={t("table.pager.label")} className={styles.pager}>
      <span className={styles.range} aria-live="polite">
        {t("table.pager.range", { from: format.format(from), to: format.format(to), total: format.format(total) })}
      </span>
      <span className={styles.pagerButtons}>
        <Button
          size="sm"
          variant="secondary"
          icon={<ChevronBack size={16} />}
          disabled={page <= 1}
          onClick={() => {
            onPage(page - 1);
          }}
        >
          {t("table.pager.previous")}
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
          {t("table.pager.next")}
        </Button>
      </span>
    </nav>
  );
}
