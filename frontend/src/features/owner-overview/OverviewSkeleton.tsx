/** O01 loading: grey blocks shaped like the hero, the four cards and the health card, with the delayed "Loading…" line. */
import { useTranslation } from "react-i18next";
import { LoadingState } from "../../design-system";
import styles from "./OverviewSkeleton.module.css";

export function OverviewSkeleton() {
  const { t } = useTranslation("owner-overview");
  return (
    <div>
      <div className={styles.blocks} aria-hidden="true">
        <span className={styles.hero} />
        {[0, 1, 2, 3].map((index) => (
          <span key={index} className={styles.card} />
        ))}
        <span className={styles.wide} />
      </div>
      <LoadingState label={t("overview.loading")} />
    </div>
  );
}
