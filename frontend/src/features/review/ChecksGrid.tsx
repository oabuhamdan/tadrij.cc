/** The three checks the server can honestly make; a failed one uses the warning style, as in the design. */
import { useTranslation } from "react-i18next";
import type { components } from "../../api/schema";
import styles from "./ChecksGrid.module.css";

type Checks = components["schemas"]["ReviewChecks"];
const CHECKS = ["secure_link", "not_in_topic", "level_offered"] as const;

export function ChecksGrid({ checks }: { checks: Checks }) {
  const { t } = useTranslation("review");
  return (
    <ul className={styles.grid} aria-label={t("detail.checks.label")}>
      {CHECKS.map((name) => {
        const passed = checks[name];
        return (
          <li key={name} className={`${styles.check} ${passed ? "" : styles.failed}`}>
            <span className={styles.mark} aria-hidden="true">
              {passed ? "✓" : "!"}
            </span>
            {t(`detail.checks.${name}`)}
            <span className="visually-hidden">: {t(passed ? "detail.checks.passed" : "detail.checks.failed")}</span>
          </li>
        );
      })}
    </ul>
  );
}
