/** One registered session (S05): date chip (amber "Today" or the weekday), title, time line with the countdown wording, and the action. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { calendarDate, toDate } from "../../clock/clockSource";
import { formatRelative, formatTime, useNow, useTimeZone } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import { AddToCalendarButton } from "../live/AddToCalendarButton";
import { countdownAt } from "../live/countdown";
import { formatDayOfMonth, formatWeekday } from "../live/format";
import { useSessionWords } from "../live/useSessionWords";
import { JoinAction } from "./JoinAction";
import { joinStateAt } from "./joinState";
import styles from "./SessionCard.module.css";
import type { MyLiveSessionData } from "./useMyLive";

/** "starts in 1h 30m", "starts in 5m", "Live now", or "in 2 days" when over a day away. */
function useWhenLeft(session: MyLiveSessionData): string {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const now = useNow();
  const { phase, parts } = countdownAt(
    Date.parse(session.starts_at),
    Date.parse(session.ends_at),
    now.getTime(),
  );
  if (phase === "live" || phase === "ended") return t("my-live:liveNow");
  if (phase === "days")
    return formatRelative(toDate(Date.parse(session.starts_at)), now, lang);
  const minutes = parts.hours > 0 ? parts.minutes : Math.max(parts.minutes, 1);
  return parts.hours > 0
    ? t("my-live:startsInHM", { hours: parts.hours, minutes })
    : t("my-live:startsInM", { minutes });
}

export function SessionCard({ session }: { session: MyLiveSessionData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const now = useNow().getTime();
  const words = useSessionWords();
  const title = useLocalized(session.title);
  const trainer = useLocalized(session.trainer.name);
  const left = useWhenLeft(session);
  const starts = toDate(Date.parse(session.starts_at));
  const today =
    calendarDate(starts.getTime(), zone) === calendarDate(now, zone);
  const joinable =
    joinStateAt(
      Date.parse(session.join_opens_at),
      Date.parse(session.ends_at),
      now,
    ) !== "over";

  return (
    <li className={`${styles.card} ${today ? styles.today : ""}`}>
      <span className={`${styles.chip} ${today ? styles.chipToday : ""}`}>
        <span className={styles.chipLabel}>
          {today
            ? t("live:session.status.today")
            : formatWeekday(starts, lang, zone)}
        </span>
        <strong className={styles.chipDay}>
          {formatDayOfMonth(starts, lang, zone)}
        </strong>
      </span>
      <span className={styles.body}>
        <strong className={styles.title} dir="auto">
          {title}
        </strong>
        <span className={styles.meta}>
          {t("my-live:meta", {
            time: formatTime(starts, lang, zone),
            platform: words.platform(session.platform),
            trainer,
            left,
          })}
        </span>
      </span>
      {today ? (
        <JoinAction session={session} />
      ) : joinable ? (
        <AddToCalendarButton slug={session.slug} />
      ) : null}
      {today ? null : (
        <Link to={`/live/${session.slug}`} className={styles.details}>
          {t("my-live:details")}
        </Link>
      )}
    </li>
  );
}
