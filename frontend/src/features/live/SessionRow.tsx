/** One dated row of the timeline: dot, day and time, title with trainer, path badge and the action. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { ButtonLink } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { AddToCalendarButton } from "./AddToCalendarButton";
import styles from "./SessionRow.module.css";
import type { LiveSessionCardData } from "./useLiveSessions";
import { useSessionWords } from "./useSessionWords";

interface SessionRowProps {
  session: LiveSessionCardData;
  /** The first upcoming row has the amber dot. */
  first: boolean;
  /** The path's rank in the chips, picking one of two badge colours. */
  pathRank: number;
  recording: boolean;
}

export function SessionRow({
  session,
  first,
  pathRank,
  recording,
}: SessionRowProps) {
  const { t } = useTranslation();
  const words = useSessionWords();
  const title = useLocalized(session.title);
  const trainer = useLocalized(session.trainer.name);
  const path = useLocalized(session.path.title);
  const [day, time] = words.row(session.starts_at).split(" · ");
  const dotClass = recording
    ? styles.dotPast
    : first
      ? styles.dotNext
      : styles.dotUpcoming;

  return (
    <li className={styles.row}>
      <span aria-hidden="true" className={styles.rail}>
        <span className={`${styles.dot} ${dotClass}`} />
        <span className={styles.line} />
      </span>
      <div className={styles.content}>
        <span className={styles.when}>
          <strong className={styles.day}>{day}</strong>
          <span className={styles.time}>{time}</span>
        </span>
        <Link to={`/live/${session.slug}`} className={styles.title}>
          <strong className={styles.name}>
            <bdi>{title}</bdi>
          </strong>
          <span className={styles.meta}>
            {t("live:row.meta", {
              trainer,
              platform: words.platform(session.platform),
              duration: words.duration(session.duration_minutes),
            })}
          </span>
        </Link>
        <span
          className={`${styles.path} ${pathRank % 2 === 0 ? styles.pathA : styles.pathB}`}
        >
          {path}
        </span>
        {recording ? (
          <ButtonLink to={`/live/${session.slug}`} size="md">
            {t("live:watch")}
          </ButtonLink>
        ) : (
          <AddToCalendarButton slug={session.slug} />
        )}
      </div>
    </li>
  );
}
