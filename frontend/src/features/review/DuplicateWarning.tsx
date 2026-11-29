/** "It may be a duplicate": names the accepted suggestion this one resembles. */
import { useTranslation } from "react-i18next";
import type { components } from "../../api/schema";
import styles from "./DuplicateWarning.module.css";

export function DuplicateWarning({ duplicate }: { duplicate: components["schemas"]["DuplicateHint"] }) {
  const { t } = useTranslation("review");
  return (
    <div className={styles.warning} role="note">
      <strong>{t("detail.duplicate.title")}</strong>
      <span className={styles.body} dir="auto">
        {t("detail.duplicate.body", { title: duplicate.title, author: duplicate.author_name, interpolation: { escapeValue: false } })}
      </span>
    </div>
  );
}
