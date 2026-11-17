/** The i18next instance: Arabic or English, every namespace discovered, `<html lang dir>` in step. */
import i18next from "i18next";
import { initReactI18next } from "react-i18next";
import { applyToDocument, isLanguage, LANGUAGES, readStoredLanguage } from "./language";
import { buildResources, discoveredStringFiles } from "./resources";

const resources = buildResources(discoveredStringFiles());

export const i18n = i18next.createInstance();

void i18n.use(initReactI18next).init({
  resources,
  lng: readStoredLanguage(),
  supportedLngs: [...LANGUAGES],
  fallbackLng: false,
  ns: Object.keys(resources.ar),
  defaultNS: "app",
  // React renders every value as text, so i18next must not escape it a second time.
  interpolation: { escapeValue: false },
  initAsync: false,
});

/** Keeps `<html lang dir>` and the tab title on the current language. */
function onLanguage(lng: string): void {
  if (!isLanguage(lng)) return;
  applyToDocument(lng);
  document.title = i18n.t("app:brand");
}

onLanguage(i18n.language);
i18n.on("languageChanged", onLanguage);
