import { useTranslation } from "react-i18next";
import { useLanguage } from "../i18n/useLanguage";
import styles from "./Page.module.css";

/** Plain button showing the other language's name (item 2 replaces it with the navbar toggle). */
export function LanguageSwitch() {
  const { t } = useTranslation();
  const { lang, setLanguage } = useLanguage();
  const other = lang === "ar" ? "en" : "ar";
  return (
    <button
      type="button"
      className={styles.button}
      onClick={() => {
        setLanguage(other);
      }}
    >
      <span className="visually-hidden">{t("app:language.switchLabel")}</span>
      <span lang={other}>{t("app:language.switchTo")}</span>
    </button>
  );
}
