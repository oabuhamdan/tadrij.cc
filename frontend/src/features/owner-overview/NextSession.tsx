/** O01 "Your next session": date, time in the viewer's zone, platform, registered count and its checks. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PANEL_PATHS } from "../../app/shell";
import { toDate } from "../../clock/clockSource";
import { formatDate, formatTime, useTimeZone } from "../../clock";
import { useLocalized } from "../../i18n/localized";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./NextSession.module.css";
import type { Overview } from "./useOverview";

interface NextSessionProps {
  slug: string;
  session: Overview["next_session"];
  ended: Overview["recent_ended_without_recording"];
}

function Check({ done, children }: { done: boolean; children: string }) {
  return (
    <li className={styles.check}>
      <span aria-hidden="true" className={done ? styles.done : styles.todo}>
        {done ? "✓" : ""}
      </span>
      {children}
    </li>
  );
}

function SessionCard({ session }: { session: NonNullable<Overview["next_session"]> }) {
  const { t } = useTranslation("owner-overview");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const title = useLocalized(session.title);
  const topic = useLocalized(session.linked_topic?.title ?? { ar: "", en: "" });
  const start = toDate(Date.parse(session.starts_at));
  const weekday = formatDate(start, lang, zone, { day: undefined, month: undefined, weekday: "long" });
  const day = formatDate(start, lang, zone, { month: undefined });
  return (
    <>
      <div className={styles.when}>
        <span className={styles.date}>
          <span className={styles.weekday}>{weekday}</span>
          <strong className={styles.day}>{day}</strong>
        </span>
        <span className={styles.what}>
          <strong className={styles.name} dir="auto">
            {title}
          </strong>
          <span className={styles.meta}>{t("overview.session.meta", { time: formatTime(start, lang, zone), platform: session.platform })}</span>
        </span>
      </div>
      <strong className={styles.registered}>{t("overview.session.registered", { count: session.registered })}</strong>
      <ul className={styles.checks}>
        <Check done={session.linked_topic !== null}>
          {session.linked_topic ? t("overview.session.linked", { topic }) : t("overview.session.notLinked")}
        </Check>
        {session.needs_recording ? <Check done={false}>{t("overview.session.recording")}</Check> : null}
      </ul>
    </>
  );
}

function EndedNote({ ended }: { ended: NonNullable<Overview["recent_ended_without_recording"]> }) {
  const { t } = useTranslation("owner-overview");
  const title = useLocalized(ended.title);
  return <p className={styles.note}>{t("overview.session.endedNoRecording", { title })}</p>;
}

export function NextSession({ session, ended }: NextSessionProps) {
  const { t } = useTranslation("owner-overview");
  return (
    <section aria-labelledby="overview-session" className={styles.card}>
      <h2 id="overview-session" className={styles.title}>
        {t("overview.session.title")}
      </h2>
      {session ? <SessionCard session={session} /> : <p className={styles.note}>{t("overview.session.none")}</p>}
      {ended ? <EndedNote ended={ended} /> : null}
      <Link to={PANEL_PATHS.owner.live} className={styles.all}>
        {t("overview.session.all")}
      </Link>
    </section>
  );
}
