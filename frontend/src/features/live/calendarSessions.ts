/** How the calendar reads a session: its colour slot and whether it is over (by the app clock, not the server's status). */
import type { LiveSessionCardData } from "./useLiveSessions";

export type CalendarSession = LiveSessionCardData;

/** `true` once the session has ended at `nowMs`. */
export function hasEnded(session: CalendarSession, nowMs: number): boolean {
  return Date.parse(session.ends_at) <= nowMs;
}

/** Which of the two path colours a session takes: the path's rank in the chips, modulo 2. */
export function colourSlot(session: CalendarSession, pathSlugs: readonly string[]): 0 | 1 {
  const rank = pathSlugs.indexOf(session.path.slug);
  return rank > 0 && rank % 2 === 1 ? 1 : 0;
}
