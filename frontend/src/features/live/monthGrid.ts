/**
 * Pure month maths of the calendar (P08). Months are `YYYY-MM`, days `YYYY-MM-DD`; the week
 * starts on Saturday in both languages (spec "Week starts Saturday"). No `Date` objects are
 * created here: civil dates are computed from day counts, instants only through `calendarDate`.
 */
import { calendarDate } from "../../clock/clockSource";

const DAY_MS = 86_400_000;
const MONTH_PATTERN = /^(\d{4})-(0[1-9]|1[0-2])$/;
/** Days in a week. */
export const WEEK_LENGTH = 7;

/** A cell of the grid: a blank or a day of the month. */
export type GridCell = { day: number; key: string } | null;

/** `true` for a well-formed `YYYY-MM` month. */
export function isMonth(value: string | null): value is string {
  return value !== null && MONTH_PATTERN.test(value);
}

/** Splits `YYYY-MM` into numbers. */
function parts(month: string): { year: number; month: number } {
  const match = MONTH_PATTERN.exec(month);
  return { year: Number(match?.[1]), month: Number(match?.[2]) };
}

/** The month a day (`YYYY-MM-DD`) belongs to. */
export function monthOf(day: string): string {
  return day.slice(0, 7);
}

/** The month `delta` months after `month`. */
export function addMonths(month: string, delta: number): string {
  const { year, month: m } = parts(month);
  const index = year * 12 + (m - 1) + delta;
  const nextYear = Math.floor(index / 12);
  return `${String(nextYear).padStart(4, "0")}-${String((index % 12) + 1).padStart(2, "0")}`;
}

/** How many days the month has. */
export function daysInMonth(month: string): number {
  const { year, month: m } = parts(month);
  return Math.round((Date.UTC(year, m, 1) - Date.UTC(year, m - 1, 1)) / DAY_MS);
}

/** Position of the first of the month in a Saturday-first week: Saturday 0 ... Friday 6. */
export function firstWeekdayIndex(month: string): number {
  const { year, month: m } = parts(month);
  const daysSinceEpoch = Math.floor(Date.UTC(year, m - 1, 1) / DAY_MS);
  const sundayFirst = (((daysSinceEpoch + 4) % 7) + 7) % 7; // 1970-01-01 was a Thursday
  return (sundayFirst + 1) % 7;
}

/** The day key of day number `day` in `month`. */
export function dayKey(month: string, day: number): string {
  return `${month}-${String(day).padStart(2, "0")}`;
}

/** The cells of the month: leading blanks up to Saturday, the days, trailing blanks to a full week. */
export function monthGrid(month: string): GridCell[] {
  const cells: GridCell[] = Array.from({ length: firstWeekdayIndex(month) }, () => null);
  for (let day = 1; day <= daysInMonth(month); day++) {
    cells.push({ day, key: dayKey(month, day) });
  }
  while (cells.length % WEEK_LENGTH !== 0) cells.push(null);
  return cells;
}

/**
 * The instants to request for a month: one day before its first day to one day after its
 * last, in UTC, so no zone (offsets reach 14 hours) hides an event on the edge of the month.
 */
export function windowFor(month: string): { from: string; to: string } {
  const { year, month: m } = parts(month);
  return {
    from: toIso(Date.UTC(year, m - 1, 1) - DAY_MS),
    to: toIso(Date.UTC(year, m, 1) + DAY_MS),
  };
}

/** An instant as an ISO 8601 string in UTC, without creating a `Date`. */
function toIso(ms: number): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "UTC",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).formatToParts(ms);
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "00";
  return `${get("year")}-${get("month")}-${get("day")}T${get("hour")}:${get("minute")}:${get("second")}Z`;
}

/** Groups sessions by the day they start on in `zone`. */
export function groupByDay<T extends { starts_at: string }>(
  sessions: readonly T[],
  zone: string,
): Map<string, T[]> {
  const groups = new Map<string, T[]>();
  for (const session of sessions) {
    const key = calendarDate(Date.parse(session.starts_at), zone);
    groups.set(key, [...(groups.get(key) ?? []), session]);
  }
  return groups;
}

/** Keys of the grid that move the focused day. */
export type GridKey = "ArrowLeft" | "ArrowRight" | "ArrowUp" | "ArrowDown" | "Home" | "End";

/** Where focus goes from `day` on a key; in RTL the left arrow is the next day. Stays inside the month. */
export function moveFocus(day: number, key: GridKey, rtl: boolean, month: string): number {
  const weekday = (firstWeekdayIndex(month) + day - 1) % WEEK_LENGTH;
  const step = rtl ? -1 : 1;
  const target = {
    ArrowRight: day + step,
    ArrowLeft: day - step,
    ArrowDown: day + WEEK_LENGTH,
    ArrowUp: day - WEEK_LENGTH,
    Home: day - weekday,
    End: day - weekday + WEEK_LENGTH - 1,
  }[key];
  return Math.min(Math.max(target, 1), daysInMonth(month));
}
