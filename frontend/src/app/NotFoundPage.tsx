import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import styles from "./Page.module.css";

/** Any unknown URL: a localized "page not found" with a way home. */
export function NotFoundPage() {
  const { t } = useTranslation();
  return (
    <main className={styles.page}>
      <h1 className={styles.title}>{t("app:notFound.title")}</h1>
      <p className={styles.text}>{t("app:notFound.body")}</p>
      <Link className={styles.button} to="/">
        {t("app:notFound.home")}
      </Link>
    </main>
  );
}
