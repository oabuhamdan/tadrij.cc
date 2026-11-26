/** "Needs your decision" (A01, design note `n_A01`): the courses waiting for approval, or a calm empty line. */
import { useId } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import styles from "./DecisionCard.module.css";

export function DecisionCard({ coursesInReview }: { coursesInReview: number }) {
  const { t } = useTranslation();
  const titleId = useId();
  return (
    <section aria-labelledby={titleId} className={styles.card}>
      <h2 id={titleId} className={styles.title}>{t("admin-users:overview.decision.title")}</h2>
      {coursesInReview > 0 ? (
        <Link to="/admin/content" className={styles.row}>
          <span>{t("admin-users:overview.decision.courses", { count: coursesInReview })}</span>
          <strong className={styles.action}>{t("admin-users:overview.decision.review")}</strong>
        </Link>
      ) : (
        <p className={styles.none}>{t("admin-users:overview.decision.none")}</p>
      )}
    </section>
  );
}
