/** The short FAQ (P01): three native `details` items, closed on load, keyboard-operable by default. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS } from "../../app/shell";
import styles from "./Faq.module.css";

const QUESTIONS = ["account", "depths", "free", "contribute"] as const;

export function Faq() {
  const { t } = useTranslation("landing");
  return (
    <section className={styles.section} aria-labelledby="faq-title">
      <div className={styles.intro}>
        <h2 id="faq-title" className={styles.title}>
          {t("faq.heading")}
        </h2>
        <span className={styles.more}>
          {t("faq.notFound")} <Link to={PUBLIC_PATHS.contact}>{t("faq.contact")}</Link>
        </span>
      </div>
      <div className={styles.list}>
        {QUESTIONS.map((key) => (
          <details key={key} className={styles.item}>
            <summary className={styles.summary}>
              {t(`faq.${key}.q`)}
              <svg className={styles.chev} width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M6 9l6 6 6-6" />
              </svg>
            </summary>
            <p className={styles.answer}>{t(`faq.${key}.a`)}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
