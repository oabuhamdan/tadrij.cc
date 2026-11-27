/** One recording the student missed (S05): play tile, title, date, minutes, trainer, "Part of <path>" and "Watch recording". */
import { useTranslation } from "react-i18next";
import { formatDate, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { ButtonLink } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import { formatWeekday } from "../live/format";
import styles from "./RecordingRow.module.css";
import type { MyLiveSessionData } from "./useMyLive";

export function RecordingRow({ session }: { session: MyLiveSessionData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const title = useLocalized(session.title);
  const trainer = useLocalized(session.trainer.name);
  const path = useLocalized(session.path.title);
  const starts = toDate(Date.parse(session.starts_at));
  const date = `${formatWeekday(starts, lang, zone)} ${formatDate(starts, lang, zone)}`;

  return (
    <li className={styles.row}>
      <span className={styles.tile} aria-hidden="true">
        <svg width="22" height="22" viewBox="0 0 24 24">
          <path d="M8 5v14l11-7z" fill="currentColor" />
        </svg>
      </span>
      <span className={styles.body}>
        <strong className={styles.title} dir="auto">
          {title}
        </strong>
        <span className={styles.meta}>
          {t("my-live:recordingMeta", {
            date,
            minutes: session.duration_minutes,
            trainer,
          })}
          {" · "}
          {t("my-live:partOf", { path })}
        </span>
      </span>
      <ButtonLink to={`/live/${session.slug}`}>{t("my-live:watch")}</ButtonLink>
    </li>
  );
}
