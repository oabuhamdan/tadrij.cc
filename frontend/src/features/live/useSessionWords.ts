/** How a session is described in words: "Tue 20 October · 6:30 PM", its platform and its duration. */
import { useTranslation } from "react-i18next";
import { toDate } from "../../clock/clockSource";
import { formatDate, formatTime, useTimeZone } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import { durationParts, formatRowTime } from "./format";

export function useSessionWords() {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  return {
    /** "Tuesday 20 October, 6:30 PM". */
    dateTime: (startsAt: string) => {
      const instant = toDate(Date.parse(startsAt));
      return `${formatDate(instant, lang, zone, { weekday: "long" })}, ${formatTime(instant, lang, zone)}`;
    },
    row: (startsAt: string) =>
      formatRowTime(toDate(Date.parse(startsAt)), lang, zone),
    duration: (minutes: number) => {
      const { key, value } = durationParts(minutes);
      return t(`live:duration.${key}`, { count: value });
    },
    platform: (platform: "zoom" | "teams") => t(`live:platform.${platform}`),
  };
}
