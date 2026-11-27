/**
 * Date and time formatting with `Intl`, in the display zone. Arabic uses Latin digits, as in
 * the design ("22 أكتوبر · 8:00 م"); English uses `en`.
 */
import type { Language } from "../i18n/language";

/** `Intl` locale per UI language: Arabic with Latin numbering. */
export function intlLocale(lang: Language): string {
  return lang === "ar" ? "ar-u-nu-latn" : "en";
}

type Overrides = Intl.DateTimeFormatOptions;

/** "20 أكتوبر" / "October 20". */
export function formatDate(instant: Date, lang: Language, zone: string, overrides?: Overrides) {
  const options: Overrides = { day: "numeric", month: "long", timeZone: zone, ...overrides };
  return new Intl.DateTimeFormat(intlLocale(lang), options).format(instant);
}

/** "16 أكتوبر 2026" / "16 October 2026": day, month and year, day first in both languages. */
export function formatDayMonthYear(instant: Date, lang: Language, zone: string) {
  const locale = lang === "ar" ? intlLocale(lang) : "en-GB";
  const options: Overrides = { day: "numeric", month: "long", year: "numeric", timeZone: zone };
  return new Intl.DateTimeFormat(locale, options).format(instant);
}

/** "5:00 م" / "5:00 PM"; pass `{ hourCycle: "h23" }` for "17:00". */
export function formatTime(instant: Date, lang: Language, zone: string, overrides?: Overrides) {
  const options: Overrides = { hour: "numeric", minute: "2-digit", timeZone: zone, ...overrides };
  return new Intl.DateTimeFormat(intlLocale(lang), options).format(instant);
}

/** "22 أكتوبر · 8:00 م": date and time joined by a middle dot, as in the design. */
export function formatDateTime(instant: Date, lang: Language, zone: string, overrides?: Overrides) {
  return `${formatDate(instant, lang, zone, overrides)} · ${formatTime(instant, lang, zone, overrides)}`;
}

const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ["day", 86_400_000],
  ["hour", 3_600_000],
  ["minute", 60_000],
];

/** "in 3 days" / "خلال 3 أيام", "5 minutes ago": the largest whole unit between two instants. */
export function formatRelative(instant: Date, now: Date, lang: Language): string {
  const diffMs = instant.getTime() - now.getTime();
  const format = new Intl.RelativeTimeFormat(intlLocale(lang), { numeric: "always" });
  for (const [unit, unitMs] of UNITS) {
    if (Math.abs(diffMs) >= unitMs) return format.format(Math.trunc(diffMs / unitMs), unit);
  }
  return format.format(Math.trunc(diffMs / 1000), "second");
}
