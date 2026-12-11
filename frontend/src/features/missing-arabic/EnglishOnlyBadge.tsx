/** The small "English only" label of a resource written only in English; it links to the page that asks for an Arabic version. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import styles from "./EnglishOnlyBadge.module.css";
import { MISSING_ARABIC_PATH } from "../../app/shell/sitePaths";
import { useSiteSections } from "../site-sections/useSiteSections";

/** `asLink` false draws the plain label (the owner's preview must not navigate away from unsaved edits); so does a hidden page. */
export function EnglishOnlyBadge({ asLink = true }: { asLink?: boolean }) {
  const { t } = useTranslation("missing-arabic");
  const { isVisible } = useSiteSections();
  if (!asLink || !isVisible("missing-arabic")) return <span className={styles.badge}>{t("badge.label")}</span>;
  return (
    <Link to={MISSING_ARABIC_PATH} className={styles.badge} aria-label={t("badge.aria")}>
      {t("badge.label")}
    </Link>
  );
}
