/** O02 top row: title, "N students in <path>" and the name search (applied to the address 300 ms after typing). */
import { useTranslation } from "react-i18next";
import { useLocalized, type Localized } from "../../i18n/localized";
import { formatCount } from "./numberFormat";
import styles from "./StudentsHeader.module.css";

interface StudentsHeaderProps {
  pathTitle: Localized | null;
  /** The cohort size; null until the first answer. */
  total: number | null;
  search: string;
  onSearch: (text: string) => void;
}

function CountLine({ pathTitle, total }: { pathTitle: Localized; total: number }) {
  const { t } = useTranslation("owner-overview");
  const title = useLocalized(pathTitle);
  return <span className={styles.lead}>{t("students.count", { count: total, formatted: formatCount(total), path: title })}</span>;
}

export function StudentsHeader({ pathTitle, total, search, onSearch }: StudentsHeaderProps) {
  const { t } = useTranslation("owner-overview");
  return (
    <div className={styles.head}>
      <div className={styles.text}>
        <h1 className={styles.title}>{t("students.title")}</h1>
        {pathTitle && total !== null ? <CountLine pathTitle={pathTitle} total={total} /> : null}
      </div>
      <label className={styles.search}>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M21 21l-4.3-4.3" />
        </svg>
        <input
          type="search"
          aria-label={t("students.search.label")}
          placeholder={t("students.search.placeholder")}
          maxLength={80}
          value={search}
          onChange={(event) => {
            onSearch(event.target.value);
          }}
          className={styles.input}
        />
      </label>
    </div>
  );
}
