/** Stat tile count-up (design note `n_motion`: "numbers count up once when a dashboard opens"). */

/** How long the count-up runs. */
export const COUNT_UP_MS = 800;

/**
 * The number shown at `progress` (0..1) of the count-up: ease-out cubic, whole numbers on the
 * way, exactly `target` at the end.
 */
export function countUpValue(target: number, progress: number): number {
  if (progress >= 1) return target;
  if (progress <= 0) return 0;
  const eased = 1 - (1 - progress) ** 3;
  return Math.round(target * eased);
}
