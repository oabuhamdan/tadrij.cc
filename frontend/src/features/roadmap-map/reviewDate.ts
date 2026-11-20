/** The path's last review date as the header prints it. */
import { intlLocale } from "../../clock/format";
import type { Language } from "../../i18n/language";

/**
 * "28 September 2026" / "28 سبتمبر 2026" for an API date (`YYYY-MM-DD`). The date has no time,
 * so it is formatted in UTC and cannot shift a day with the viewer's zone. Null when malformed.
 */
export function formatReviewDate(
  isoDate: string,
  lang: Language,
): string | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate);
  if (!match) return null;
  const [, year, month, day] = match.map(Number);
  if (year === undefined || month === undefined || day === undefined)
    return null;
  return new Intl.DateTimeFormat(intlLocale(lang), {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(Date.UTC(year, month - 1, day));
}
