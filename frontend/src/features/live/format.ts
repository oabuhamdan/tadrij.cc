/** Display helpers of the live sessions: the duration wording and the "Tue 20 · 6:30 PM" row time. */
import { formatTime, intlLocale } from "../../clock/format";
import type { Language } from "../../i18n/language";

/** A duration as a string key and a count the strings turn into "1 hour", "45 minutes", "1.5 hours". */
export function durationParts(minutes: number): {
  key: "minutes" | "hours" | "hourAndHalf";
  value: number;
} {
  if (minutes % 60 === 0) return { key: "hours", value: minutes / 60 };
  if (minutes === 90) return { key: "hourAndHalf", value: 1.5 };
  return { key: "minutes", value: minutes };
}

/** "Tue" / "الثلاثاء" in the display zone. */
export function formatWeekday(
  instant: Date,
  lang: Language,
  zone: string,
): string {
  return new Intl.DateTimeFormat(intlLocale(lang), {
    weekday: "short",
    timeZone: zone,
  }).format(instant);
}

/** The day of the month in the display zone, Latin digits. */
export function formatDayOfMonth(
  instant: Date,
  lang: Language,
  zone: string,
): string {
  return new Intl.DateTimeFormat(intlLocale(lang), {
    day: "numeric",
    timeZone: zone,
  }).format(instant);
}

/** "Tue 20 · 6:30 PM". */
export function formatRowTime(
  instant: Date,
  lang: Language,
  zone: string,
): string {
  return `${formatWeekday(instant, lang, zone)} ${formatDayOfMonth(instant, lang, zone)} · ${formatTime(instant, lang, zone)}`;
}
