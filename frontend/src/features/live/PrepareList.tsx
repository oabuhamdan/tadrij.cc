/** "Before the session": the short plain-text list the trainer asks people to do. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import type { Localized } from "../../i18n/localized";
import styles from "./PrepareList.module.css";

export function PrepareList({ items }: { items: Localized[] }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <section className={styles.panel} aria-labelledby="live-before">
      <h2 id="live-before" className={styles.heading}>
        {t("live:session.before")}
      </h2>
      <ul className={styles.list}>
        {items.map((item) => (
          <li key={item.en}>{item[lang]}</li>
        ))}
      </ul>
    </section>
  );
}
