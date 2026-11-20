/** The size badge of a course card ("12 lessons · 6 h"), from the lesson count and the total minutes. */
import type { TFunction } from "i18next";

/** Hours with one decimal, a trailing ".0" trimmed, always Latin digits ("2.5", "6", "4.7"). */
export function courseHours(minutes: number): string {
  return String(Math.round((minutes / 60) * 10) / 10);
}

/** "12 lessons · 6 h" in the language of `t`. design note: durations are the truth, not the prototype's text. */
export function formatCourseSize(
  t: TFunction,
  count: number,
  minutes: number,
): string {
  return `${t("courses:card.lessons", { count })} · ${t("courses:card.hours", { hours: courseHours(minutes) })}`;
}
