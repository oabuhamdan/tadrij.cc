import { useTranslation } from "react-i18next";
import { DEFAULT_LANGUAGE, directionOf, isLanguage, storeLanguage, type Language } from "./language";

/** The current language and direction, and `setLanguage`, which also remembers the choice. */
export function useLanguage() {
  const { i18n } = useTranslation();
  const lang: Language = isLanguage(i18n.language) ? i18n.language : DEFAULT_LANGUAGE;
  const setLanguage = (next: Language): void => {
    storeLanguage(next);
    void i18n.changeLanguage(next);
  };
  return { lang, dir: directionOf(lang), setLanguage };
}
