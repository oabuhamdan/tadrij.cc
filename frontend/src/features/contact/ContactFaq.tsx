/** The three short answers, as native `details` (keyboard-openable). */
import { useTranslation } from "react-i18next";
import { Card } from "../../design-system";
import styles from "./Contact.module.css";

const QUESTIONS = ["account", "free", "trainer"] as const;

export function ContactFaq() {
  const { t } = useTranslation();
  return (
    <Card className={styles.sideCard}>
      <h2 className={styles.sideTitle}>{t("contact:faq.title")}</h2>
      {QUESTIONS.map((key) => (
        <details key={key} className={styles.faq}>
          <summary className={styles.faqQuestion}>{t(`contact:faq.${key}.q`)}</summary>
          <p className={styles.faqAnswer}>{t(`contact:faq.${key}.a`)}</p>
        </details>
      ))}
    </Card>
  );
}
