/** The i18next instance: Arabic or English, every namespace discovered, `<html lang dir>` in step. */
import i18next from "i18next";
import { initReactI18next } from "react-i18next";
import { applyToDocument, initialLanguage, isLanguage, LANGUAGES } from "./language";
import { buildResources, discoveredStringFiles } from "./resources";

const resources = buildResources(discoveredStringFiles());

export const i18n = i18next.createInstance();

/**
 * Values every string may use without passing them: `{{brand}}` is the brand name from the API
 * (`setBrandName`), the neutral fallback until it arrives.
 */
const interpolationDefaults = { brand: "…" };
/** The event that makes mounted components re-read their strings after the brand changed. */
const BRAND_EVENT = "brandChanged";

void i18n.use(initReactI18next).init({
  resources,
  lng: initialLanguage(),
  supportedLngs: [...LANGUAGES],
  fallbackLng: false,
  ns: Object.keys(resources.ar),
  defaultNS: "app",
  // React renders every value as text, so i18next must not escape it a second time.
  interpolation: { escapeValue: false, defaultVariables: interpolationDefaults },
  react: { bindI18n: `languageChanged ${BRAND_EVENT}` },
  initAsync: false,
});

/** Sets what `{{brand}}` reads in every string and re-renders the strings in use. */
export function setBrandName(name: string): void {
  if (interpolationDefaults.brand === name) return;
  interpolationDefaults.brand = name;
  i18n.emit(BRAND_EVENT);
}

/** Keeps `<html lang dir>` on the current language (the page title is set by `usePageTitle`). */
function onLanguage(lng: string): void {
  if (!isLanguage(lng)) return;
  applyToDocument(lng);
}

onLanguage(i18n.language);
i18n.on("languageChanged", onLanguage);
