/** P13 "how contributions work": three numbered steps. */
import { useTranslation } from "react-i18next";
import styles from "./HowItWorks.module.css";

const STEPS = ["suggest", "review", "appear"] as const;

export function HowItWorks() {
  const { t } = useTranslation("contributions");
  return (
    <section aria-label={t("page.how.label")}>
      <ol className={styles.steps}>
        {STEPS.map((step, index) => (
          <li key={step} className={styles.step}>
            <span className={styles.number} aria-hidden="true">
              {index + 1}
            </span>
            <span className={styles.text}>
              <strong className={styles.title}>{t(`page.how.${step}.title`)}</strong>
              <span className={styles.body}>{t(`page.how.${step}.body`)}</span>
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}
