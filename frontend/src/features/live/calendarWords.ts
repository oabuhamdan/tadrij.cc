/** Wording of the calendar: month and day names from `Intl` for civil dates (`YYYY-MM-DD`), zone-free. */
import { toDate } from "../../clock/clockSource";
import { formatDate } from "../../clock";
import type { Language } from "../../i18n/language";

/** Noon UTC of a civil date: the same calendar day in every zone `Intl` is asked about. */
function civil(key: string): Date {
  const [year, month, day] = key.split("-").map(Number);
  return toDate(Date.UTC(year ?? 1970, (month ?? 1) - 1, day ?? 1, 12));
}

/** "October 2026" / "أكتوبر 2026". */
export function monthTitle(month: string, lang: Language): string {
  return formatDate(civil(`${month}-01`), lang, "UTC", {
    day: undefined,
    year: "numeric",
  });
}

/** "22 October" / "October 22". */
export function dayTitle(key: string, lang: Language): string {
  return formatDate(civil(key), lang, "UTC");
}

/** The weekday names of a Saturday-first week (3 Oct 2026 was a Saturday). */
export function weekdayNames(lang: Language): string[] {
  return Array.from({ length: 7 }, (_, index) =>
    formatDate(civil(`2026-10-${String(3 + index).padStart(2, "0")}`), lang, "UTC", {
      day: undefined,
      month: undefined,
      weekday: "short",
    }),
  );
}

const CHIP_WORDS = 3;

/** The short form of a title for a grid chip: its first three words (the day panel shows it in full). */
export function chipTitle(title: string): string {
  const words = title.split(/\s+/);
  return words.length > CHIP_WORDS ? `${words.slice(0, CHIP_WORDS).join(" ")}…` : title;
}
