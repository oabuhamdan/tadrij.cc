/** Small pure rules of the course page: how a lesson length reads and which lesson is selected. */

/** "8:20" for a lesson length; "1:02:05" once it passes an hour. Latin digits in both languages. */
export function formatLessonLength(seconds: number): string {
  const total = Math.max(0, Math.round(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const rest = String(total % 60).padStart(2, "0");
  if (hours === 0) return `${minutes}:${rest}`;
  return `${hours}:${String(minutes).padStart(2, "0")}:${rest}`;
}

/**
 * The lesson position `?lesson=` names; `fallback` (1 by default, a tracked student's first unfinished
 * lesson when known) when it is absent, not a whole number, or outside 1..count.
 */
export function selectedPosition(
  param: string | null,
  count: number,
  fallback = 1,
): number {
  if (param === null || !/^\d{1,3}$/.test(param)) return fallback;
  const position = Number(param);
  return position >= 1 && position <= count ? position : fallback;
}
