/**
 * The language toggle (SiteHeader.dc.html): shows the other language's name and is labelled in
 * that language ("Switch language to English"), so it reads right for the person who needs it.
 */
import { useTranslation } from "react-i18next";
import { storeLanguage } from "../../i18n/language";
import { useLanguage } from "../../i18n/useLanguage";
import { twinPath } from "../../features/seo/languagePrefix";
import styles from "./LanguageButton.module.css";

interface LanguageButtonProps {
  /** "header" outlined on white; "footer" outlined on ink; "menu" a pill (M01). */
  look: "header" | "footer" | "menu";
}

/** Remembers the choice and loads the other language's twin of this page (a full load; ADR 0011). */
export function LanguageButton({ look }: LanguageButtonProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const other = lang === "ar" ? "en" : "ar";
  return (
    <button
      type="button"
      lang={other}
      className={[styles.button, look === "header" ? undefined : styles[look]].filter(Boolean).join(" ")}
      aria-label={t("app:language.switchAria")}
      onClick={() => {
        storeLanguage(other);
        const { pathname, search, hash } = window.location;
        window.location.assign(twinPath(`${pathname}${search}${hash}`, other));
      }}
    >
      {t("app:language.otherName")}
    </button>
  );
}
