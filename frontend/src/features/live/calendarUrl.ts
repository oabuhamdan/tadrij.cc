/** The address of a session's `.ics` file, titled in the reader's language. */
import type { Language } from "../../i18n/language";

export function calendarFileUrl(slug: string, lang: Language): string {
  return `/api/live/sessions/${encodeURIComponent(slug)}/calendar.ics?lang=${lang}`;
}
