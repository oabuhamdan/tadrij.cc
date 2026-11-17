/**
 * Pure clock maths (no React): where "now" comes from and which zone it is shown in.
 * The server's `/api/time` is the source of truth (roadmap Decision "never read the system
 * clock directly"); the browser clock only measures time elapsed since that answer.
 */

/** The answer of `GET /api/time`. */
export interface ServerTime {
  now: string;
  timezone: string;
  frozen: boolean;
}

export interface ClockSource {
  /** Server time minus browser time when the answer arrived, in ms. */
  offsetMs: number;
  /** The server's instant when its clock is frozen (e2e, tests), else null. */
  frozenAtMs: number | null;
  /** The platform zone from the API, or null when the API did not answer. */
  serverZone: string | null;
}

/** Decision "times in the viewer's time zone, Amman by default". */
export const DEFAULT_ZONE = "Asia/Amman";

/** Used when `/api/time` fails, so an offline dev page still renders. */
export const BROWSER_CLOCK: ClockSource = { offsetMs: 0, frozenAtMs: null, serverZone: null };

/** The clock source for a server answer received at browser time `receivedAtMs`. */
export function clockFromServer(time: ServerTime, receivedAtMs: number): ClockSource {
  const serverMs = Date.parse(time.now);
  if (Number.isNaN(serverMs)) return BROWSER_CLOCK;
  return {
    offsetMs: serverMs - receivedAtMs,
    frozenAtMs: time.frozen ? serverMs : null,
    serverZone: time.timezone,
  };
}

/** The app's instant (epoch ms) when the browser clock reads `browserNowMs`. */
export function instantAt(source: ClockSource, browserNowMs: number): number {
  return source.frozenAtMs ?? browserNowMs + source.offsetMs;
}

/** The viewer's zone, else the platform zone from the API, else Amman. */
export function displayZone(browserZone: string | undefined, source: ClockSource): string {
  return browserZone || source.serverZone || DEFAULT_ZONE;
}

/** The calendar date (`YYYY-MM-DD`) of an instant in a zone. */
export function calendarDate(instantMs: number, zone: string): string {
  // en-CA formats as YYYY-MM-DD with Latin digits.
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: zone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(instantMs);
}

/** The browser's resolved IANA zone, if it reports one. */
export function browserZone(): string | undefined {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || undefined;
}

/** The browser clock; only this module and the provider read it. */
export function browserNow(): number {
  return Date.now();
}

/** A `Date` for an instant; the one place components get Date objects from. */
export function toDate(instantMs: number): Date {
  return new Date(instantMs);
}
