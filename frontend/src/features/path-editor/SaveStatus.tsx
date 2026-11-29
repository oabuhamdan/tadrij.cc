/** The autosave state of a form as a live region ("Saving...", "Saved", "Could not save, try again"), so a screen reader hears it. */
import { useTranslation } from "react-i18next";
import type { AutosaveState } from "./autosave";
import styles from "./SaveStatus.module.css";

export function SaveStatus({ state }: { state: AutosaveState }) {
  const { t } = useTranslation("path-editor");
  const text = state === "idle" ? "" : t(`autosave.${state}`);
  return (
    <p
      role="status"
      className={state === "failed" ? styles.failed : styles.status}
    >
      {text}
    </p>
  );
}
