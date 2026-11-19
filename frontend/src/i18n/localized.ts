/** A text in both site languages, as the API sends bilingual content (`Localized` on the API). */
import { useLanguage } from "./useLanguage";

export interface Localized {
  ar: string;
  en: string;
}

/** The reader's language of a bilingual text. */
export function useLocalized(text: Localized): string {
  return text[useLanguage().lang];
}
