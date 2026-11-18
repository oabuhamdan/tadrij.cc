/**
 * Depths a learner can target, shallow to deep (`docs/design.md` depth note), and the keyboard
 * rule of the depth switch: the ARIA radio pattern, with left and right meaning "visually
 * previous / next", so in RTL ArrowLeft moves to the next depth.
 */

export const DEPTHS = ["essentials", "practitioner", "mastery"] as const;
export type Depth = (typeof DEPTHS)[number];

export type Direction = "ltr" | "rtl";

/** Index step per key: +1 is the next depth in reading order. */
function stepOf(key: string, dir: Direction): number | "first" | "last" | null {
  switch (key) {
    case "ArrowDown":
      return 1;
    case "ArrowUp":
      return -1;
    case "ArrowRight":
      return dir === "ltr" ? 1 : -1;
    case "ArrowLeft":
      return dir === "ltr" ? -1 : 1;
    case "Home":
      return "first";
    case "End":
      return "last";
    default:
      return null;
  }
}

/**
 * The index a key moves the selection to, skipping disabled indexes and wrapping at the ends;
 * null when the key does not move the selection.
 */
export function depthAfterKey(
  key: string,
  current: number,
  dir: Direction,
  disabled: readonly number[] = [],
  count: number = DEPTHS.length,
): number | null {
  const step = stepOf(key, dir);
  if (step === null) return null;
  const direction = step === "last" ? -1 : step === "first" ? 1 : step;
  let index = step === "first" ? 0 : step === "last" ? count - 1 : current + step;
  for (let tries = 0; tries < count; tries += 1) {
    const wrapped = (index + count) % count;
    if (!disabled.includes(wrapped)) return wrapped;
    index = wrapped + direction;
  }
  return null;
}
