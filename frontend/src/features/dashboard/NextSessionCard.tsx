/** "Your next session": the soonest registered session as one link, or an empty state pointing at the live page. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS } from "../../app/shell";
import { calendarDate, toDate } from "../../clock/clockSource";
import { formatTime, useNow, useTimeZone } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import { formatDayOfMonth, formatWeekday } from "../live/format";
import { useSessionWords } from "../live/useSessionWords";
import type { MyLiveSessionData } from "../my-live/useMyLive";
import styles from "./NextSessionCard.module.css";

function SessionLink({ session }: { session: MyLiveSessionData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const now = useNow().getTime();
  const words = useSessionWords();
  const title = useLocalized(session.title);
  const starts = toDate(Date.parse(session.starts_at));
  const today = calendarDate(starts.getTime(), zone) === calendarDate(now, zone);
  return (
    <Link to={`/live/${session.slug}`} className={styles.card}>
      <span className={`${styles.chip} ${today ? styles.chipToday : ""}`}>
        <span className={styles.chipLabel}>{today ? t("live:session.status.today") : formatWeekday(starts, lang, zone)}</span>
        <strong className={styles.chipDay}>{formatDayOfMonth(starts, lang, zone)}</strong>
      </span>
      <span className={styles.body}>
        <span className={styles.kicker}>{t("dashboard:session.title")}</span>
        <strong className={styles.name} dir="auto">{title}</strong>
        <span className={styles.meta}>
          {t("dashboard:session.meta", { time: formatTime(starts, lang, zone), platform: words.platform(session.platform) })}
        </span>
      </span>
    </Link>
  );
}

export function NextSessionCard({ session }: { session: MyLiveSessionData | null }) {
  const { t } = useTranslation();
  if (session) return <SessionLink session={session} />;
  return (
    <section className={`${styles.card} ${styles.empty}`} aria-labelledby="dashboard-session">
      <span className={styles.body}>
        <h2 id="dashboard-session" className={styles.kicker}>{t("dashboard:session.title")}</h2>
        <span className={styles.meta}>{t("dashboard:session.empty")}</span>
        <Link to={PUBLIC_PATHS.live} className={styles.browse}>{t("dashboard:session.browse")}</Link>
      </span>
    </section>
  );
}
