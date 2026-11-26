/** The "sent for review" message after a suggestion; focus moves here so it is announced and the form's place is not lost. */
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PANEL_PATHS } from "../../app/shell";
import styles from "./ContributeForm.module.css";

export function SuggestionSent() {
  const { t } = useTranslation("contributions");
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.focus();
  }, []);
  return (
    <div ref={ref} role="status" tabIndex={-1} className={styles.sent}>
      <strong>{`✓ ${t("form.sent")}`}</strong>
      <Link to={PANEL_PATHS.student.contrib}>{t("form.followIt")}</Link>
    </div>
  );
}
