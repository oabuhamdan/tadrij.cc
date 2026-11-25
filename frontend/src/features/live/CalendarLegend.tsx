/** The legend under the grid: the live paths in their two colours and the ended style. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./CalendarLegend.module.css";
import { useLivePaths } from "./useLiveSessions";

export function CalendarLegend() {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const paths = useLivePaths().data ?? [];
  return (
    <ul className={styles.legend}>
      {paths.map((path, rank) => (
        <li key={path.slug} className={styles.item}>
          <span aria-hidden="true" className={`${styles.swatch} ${rank % 2 === 1 ? styles.slotB : styles.slotA}`} />
          {path.title[lang]}
        </li>
      ))}
      <li className={styles.item}>
        <span aria-hidden="true" className={`${styles.swatch} ${styles.ended}`} />
        {t("live:calendar.legend.ended")}
      </li>
    </ul>
  );
}
