/** The side panel of the selected day: its sessions with status chip and call to action, or the empty text. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { formatTime, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { PUBLIC_PATHS } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import { hasEnded, type CalendarSession } from "./calendarSessions";
import { dayTitle } from "./calendarWords";
import styles from "./DayPanel.module.css";
import { useSessionWords } from "./useSessionWords";

interface DayPanelProps {
  dayKey: string;
  today: string;
  sessions: CalendarSession[];
  nowMs: number;
}

export function DayPanel({ dayKey, today, sessions, nowMs }: DayPanelProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const words = useSessionWords();
  const date = dayTitle(dayKey, lang);
  const heading = dayKey === today ? t("live:calendar.day.today", { date }) : date;

  return (
    <aside className={styles.panel} aria-labelledby="calendar-day-heading">
      <h2 id="calendar-day-heading" className={styles.title}>
        {heading}
      </h2>
      {sessions.length === 0 ? <p className={styles.empty}>{t("live:calendar.day.empty")}</p> : null}
      {sessions.map((session) => {
        const ended = hasEnded(session, nowMs);
        const recording = ended && session.has_recording;
        const status = ended
          ? t(recording ? "live:calendar.status.ended" : "live:calendar.status.endedPlain")
          : t(dayKey === today ? "live:calendar.status.today" : "live:calendar.status.upcoming");
        return (
          <Link key={session.slug} to={`/live/${session.slug}`} className={styles.session}>
            <span className={`${styles.status} ${ended ? styles.statusEnded : ""}`}>{status}</span>
            <strong className={styles.name} dir="auto">
              {session.title[lang]}
            </strong>
            <span className={styles.meta}>
              {t("live:calendar.meta", {
                time: formatTime(toDate(Date.parse(session.starts_at)), lang, zone),
                platform: words.platform(session.platform),
                trainer: session.trainer.name[lang],
                duration: words.duration(session.duration_minutes),
              })}
            </span>
            <span className={styles.cta}>{t(recording ? "live:calendar.cta.recording" : ended ? "live:calendar.cta.detailsOnly" : "live:calendar.cta.details")}</span>
          </Link>
        );
      })}
      <Link to={PUBLIC_PATHS.live} className={styles.all}>
        {t("live:calendar.allAsList")}
      </Link>
    </aside>
  );
}
