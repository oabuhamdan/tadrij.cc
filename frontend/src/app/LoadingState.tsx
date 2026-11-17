import { useTranslation } from "react-i18next";
import styles from "./Page.module.css";

/** Shown while the app clock loads; announced politely to screen readers. */
export function LoadingState() {
  const { t } = useTranslation();
  return (
    <div role="status" aria-live="polite" className={styles.status}>
      {t("app:loading")}
    </div>
  );
}
