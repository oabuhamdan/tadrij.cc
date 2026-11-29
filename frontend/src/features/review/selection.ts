/** Which waiting suggestion is open: the `?open=` one when it is still waiting, else the first. Pure so it is tested alone. */
import type { ReviewItem } from "./reviewTypes";

export function openItem(waiting: readonly ReviewItem[], openId: string | null): ReviewItem | null {
  return waiting.find((item) => String(item.id) === openId) ?? waiting[0] ?? null;
}

/** The suggestion `step` places from `current` (1 = next, -1 = previous), stopping at both ends. */
export function moveSelection(waiting: readonly ReviewItem[], current: ReviewItem | null, step: 1 | -1): ReviewItem | null {
  if (waiting.length === 0) return null;
  const index = current ? waiting.findIndex((item) => item.id === current.id) : 0;
  return waiting[Math.min(waiting.length - 1, Math.max(0, index + step))] ?? null;
}

/** The ring's numbers: reviewed today of everything that was or is waiting today. */
export function dayProgress(decidedToday: number, waiting: number): { done: number; total: number } {
  return { done: decidedToday, total: decidedToday + waiting };
}
