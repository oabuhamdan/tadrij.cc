/**
 * The language toggle (SiteHeader.dc.html): shows the other language's name and is labelled in
 * that language ("Switch language to English"), so it reads right for the person who needs it.
 */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./LanguageButton.module.css";

interface LanguageButtonProps {
  /** "header" outlined on white; "footer" outlined on ink; "menu" a pill (M01). */
  look: "header" | "footer" | "menu";
}

/** Switches to the other language; `useLanguage` remembers the choice. */
export function LanguageButton({ look }: LanguageButtonProps) {
  const { t } = useTranslation();
  const { lang, setLanguage } = useLanguage();
  const other = lang === "ar" ? "en" : "ar";
  return (
    <button
      type="button"
      lang={other}
      className={[styles.button, look === "header" ? undefined : styles[look]].filter(Boolean).join(" ")}
      aria-label={t("app:language.switchAria")}
      onClick={() => {
        setLanguage(other);
      }}
    >
      {t("app:language.otherName")}
    </button>
  );
}
