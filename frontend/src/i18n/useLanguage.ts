import { useTranslation } from "react-i18next";
import { DEFAULT_LANGUAGE, directionOf, isLanguage, type Language } from "./language";

/** The current language (from the address prefix) and its direction. Switching is `LanguageButton`. */
export function useLanguage() {
  const { i18n } = useTranslation();
  const lang: Language = isLanguage(i18n.language) ? i18n.language : DEFAULT_LANGUAGE;
  return { lang, dir: directionOf(lang) };
}
