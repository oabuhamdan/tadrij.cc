/** "2 hours ago" for the "when" line, from the app clock's `now`; null under a minute (the screen says "just now"). */
import { formatRelative } from "../../clock/format";
import { toDate } from "../../clock/clockSource";
import type { Language } from "../../i18n/language";

/** `at` is an ISO timestamp from the API; `now` comes from `useNow`. */
export function relativeAge(at: string, now: Date, lang: Language): string | null {
  const instantMs = Date.parse(at);
  if (Number.isNaN(instantMs) || now.getTime() - instantMs < 60_000) return null;
  return formatRelative(toDate(instantMs), now, lang);
}
