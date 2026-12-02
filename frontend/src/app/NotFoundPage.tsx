import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import styles from "./Page.module.css";
import { HOME_PATH, SiteLayout, usePageTitle } from "./shell";

/** Any unknown URL: a localized "page not found" inside the shell, with a way home. */
export function NotFoundPage() {
  const { t } = useTranslation();
  usePageTitle(t("app:notFound.title"), { noindex: true });
  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("app:notFound.crumb")}>
      <div className={styles.page}>
        <h1 className={styles.title}>{t("app:notFound.title")}</h1>
        <p className={styles.text}>{t("app:notFound.body")}</p>
        <Link className={styles.button} to={HOME_PATH}>
          {t("app:notFound.home")}
        </Link>
      </div>
    </SiteLayout>
  );
}
