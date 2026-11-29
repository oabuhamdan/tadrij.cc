/** "October 2026" / "أكتوبر 2026" for an API date (`YYYY-MM-DD`), in UTC so the zone cannot move it a month. Null when malformed. */
import { intlLocale } from "../../clock/format";
import type { Language } from "../../i18n/language";

export function joinedMonth(isoDate: string, lang: Language): string | null {
  const match = /^(\d{4})-(\d{2})-\d{2}$/.exec(isoDate);
  if (!match) return null;
  const [year, month] = [Number(match[1]), Number(match[2])];
  return new Intl.DateTimeFormat(intlLocale(lang), { month: "long", year: "numeric", timeZone: "UTC" }).format(Date.UTC(year, month - 1, 1));
}
