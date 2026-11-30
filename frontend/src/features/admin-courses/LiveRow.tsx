/** One live session (A04): date, platform, trainer, registrations, the derived state chip and a Details link to the public session. */
import { useTranslation } from "react-i18next";
import { formatDateTime, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { ButtonLink } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./Rows.module.css";
import type { AdminLive } from "./useAdminLive";

const CHIP_CLASS = {
  today: styles.waiting,
  upcoming: styles.good,
  ended_recorded: styles.good,
  ended_no_recording: styles.warn,
} as const;

/** A live session row; the chip comes from the API-derived state. */
export function LiveRow({ session }: { session: AdminLive }) {
  const { t } = useTranslation("admin-courses");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const title = session.title[lang];
  const when = formatDateTime(toDate(Date.parse(session.starts_at)), lang, zone);
  return (
    <li className={styles.row}>
      <span className={styles.text}>
        <strong dir="auto" className={styles.title}>
          {title}
        </strong>
        <span className={styles.meta}>
          {t("live.meta", {
            when,
            platform: session.platform,
            trainer: session.trainer.name[lang],
            count: session.registrations,
          })}
        </span>
      </span>
      <span className={`${styles.chip} ${CHIP_CLASS[session.state]}`}>{t(`live.state.${session.state}`)}</span>
      <ButtonLink size="md" variant="secondary" to={`/live/${session.slug}`} aria-label={t("live.detailsNamed", { title })}>
        {t("live.details")}
      </ButtonLink>
    </li>
  );
}
