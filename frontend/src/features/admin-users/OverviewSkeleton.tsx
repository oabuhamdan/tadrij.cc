/** A01 loading: four grey cards and a wide block, with the delayed "Loading…" status line. */
import { useTranslation } from "react-i18next";
import { LoadingState } from "../../design-system";
import styles from "./OverviewSkeleton.module.css";

export function OverviewSkeleton() {
  const { t } = useTranslation();
  return (
    <div>
      <div className={styles.cards} aria-hidden="true">
        {[0, 1, 2, 3].map((index) => (
          <span key={index} className={styles.card} />
        ))}
        <span className={styles.wide} />
      </div>
      <LoadingState label={t("admin-users:overview.loading")} />
    </div>
  );
}
