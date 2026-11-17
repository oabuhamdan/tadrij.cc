import { useTranslation } from "react-i18next";
import styles from "./Page.module.css";

/** The router's error element: a localized message and a reload button, never error details. */
export function RouteErrorPage() {
  const { t } = useTranslation();
  return (
    <main className={styles.page}>
      <h1 className={styles.title}>{t("app:error.title")}</h1>
      <p className={styles.text}>{t("app:error.body")}</p>
      <button
        type="button"
        className={styles.button}
        onClick={() => {
          window.location.reload();
        }}
      >
        {t("app:error.reload")}
      </button>
    </main>
  );
}
