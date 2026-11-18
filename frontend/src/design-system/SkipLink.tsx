/** "Skip to content": the first focusable element of every page, visible only on focus. */
import { useTranslation } from "react-i18next";
import styles from "./SkipLink.module.css";

/** Jumps to `<main id="main">`, which every layout renders. */
export function SkipLink() {
  const { t } = useTranslation();
  return (
    <a className={styles.skip} href="#main">
      {t("design-system:skipToContent")}
    </a>
  );
}
