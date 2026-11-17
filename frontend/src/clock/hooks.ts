import { useContext, useEffect, useMemo, useState } from "react";
import {
  browserNow,
  browserZone,
  calendarDate,
  displayZone,
  instantAt,
  toDate,
} from "./clockSource";
import { ClockContext } from "./context";

/** The current instant, re-rendering every `intervalMs`; constant when the server clock is frozen. */
export function useNow(intervalMs = 1000): Date {
  const source = useContext(ClockContext);
  const frozen = source.frozenAtMs !== null;
  const [browserMs, setBrowserMs] = useState(browserNow);
  useEffect(() => {
    if (frozen) return;
    const timer = window.setInterval(() => {
      setBrowserMs(browserNow());
    }, intervalMs);
    return () => {
      window.clearInterval(timer);
    };
  }, [frozen, intervalMs]);
  const instant = instantAt(source, browserMs);
  return useMemo(() => toDate(instant), [instant]);
}

/** The display zone: the viewer's own, else the platform zone (Amman). */
export function useTimeZone(): string {
  const source = useContext(ClockContext);
  return displayZone(browserZone(), source);
}

/** Today's date (`YYYY-MM-DD`) in the display zone, checked once a minute. */
export function useToday(): string {
  const now = useNow(60_000);
  const zone = useTimeZone();
  return calendarDate(now.getTime(), zone);
}
