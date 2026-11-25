/**
 * The countdown rule of a live session (design note "Live session countdown", CONTEXT "Countdown"):
 * over 24 h the days are shown, under 24 h hours and minutes, under 10 min "Starting soon",
 * between start and end "Live now", after the end "Ended". Pure, in epoch milliseconds: the caller passes `now` from the app clock.
 */
const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;
const STARTING_SOON_MS = 10 * MINUTE_MS;

export type CountdownPhase = "days" | "hours" | "soon" | "live" | "ended";

export interface CountdownParts {
  days: number;
  hours: number;
  minutes: number;
  seconds: number;
}

export interface Countdown {
  phase: CountdownPhase;
  /** Time left until the start; all zero once the session has started. */
  parts: CountdownParts;
}

const ZERO: CountdownParts = { days: 0, hours: 0, minutes: 0, seconds: 0 };

/** Splits a duration in milliseconds into whole days, hours, minutes and seconds. */
export function splitDuration(ms: number): CountdownParts {
  const total = Math.max(0, Math.floor(ms / 1000));
  return {
    days: Math.floor(total / 86_400),
    hours: Math.floor((total % 86_400) / 3600),
    minutes: Math.floor((total % 3600) / 60),
    seconds: total % 60,
  };
}

/** The phase and the time left of a session at `now` (the end instant itself counts as ended). */
export function countdownAt(
  startsMs: number,
  endsMs: number,
  nowMs: number,
): Countdown {
  const untilStart = startsMs - nowMs;
  if (nowMs >= endsMs) return { phase: "ended", parts: ZERO };
  if (untilStart <= 0) return { phase: "live", parts: ZERO };
  const parts = splitDuration(untilStart);
  if (untilStart < STARTING_SOON_MS) return { phase: "soon", parts };
  return { phase: untilStart > DAY_MS ? "days" : "hours", parts };
}

/** True when the join link may be shown (10 minutes before the start until the end). */
export function inJoinWindow(
  startsMs: number,
  endsMs: number,
  nowMs: number,
): boolean {
  return nowMs >= startsMs - STARTING_SOON_MS && nowMs < endsMs;
}

/** The server answers differently from now on: the join link is due but missing, or the session ended but the detail still says otherwise. */
export function needsReload(state: {
  windowOpen: boolean;
  registered: boolean;
  canJoin: boolean;
  ended: boolean;
  status: string;
}): boolean {
  const missingJoin = state.windowOpen && state.registered && !state.canJoin;
  const missingRecording = state.ended && state.status !== "ended";
  return missingJoin || missingRecording;
}
