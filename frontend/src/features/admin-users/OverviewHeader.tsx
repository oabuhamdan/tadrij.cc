/** A01 top row: the admin's greeting, the headline about decisions, and the 7/30/90 day buttons. */
import { useTranslation } from "react-i18next";
import { useNow, useTimeZone } from "../../clock";
import { Avatar } from "../../design-system";
import { firstName, greetingPart, hourInZone } from "./greeting";
import styles from "./OverviewHeader.module.css";
import { OVERVIEW_PERIODS, type OverviewDays } from "./useOverview";

interface OverviewHeaderProps {
  days: OverviewDays;
  onDays: (days: OverviewDays) => void;
  /** Courses waiting for a decision; null until the numbers have loaded. */
  waiting: number | null;
  name: string;
}

export function OverviewHeader({ days, onDays, waiting, name }: OverviewHeaderProps) {
  const { t } = useTranslation();
  const now = useNow(60_000);
  const zone = useTimeZone();
  const part = greetingPart(hourInZone(now, zone));
  return (
    <div className={styles.head}>
      <div className={styles.who}>
        <Avatar name={name} size={52} decorative />
        <div className={styles.text}>
          <h1 className={styles.title}>{t(`admin-users:overview.greeting.${part}`, { name: firstName(name) })}</h1>
          <span className={styles.lead}>
            {t("admin-users:overview.lead")}{" "}
            {waiting === null ? null : waiting > 0 ? (
              <span className={styles.alert}>{t("admin-users:overview.decision.headline", { count: waiting })}</span>
            ) : (
              <span>{t("admin-users:overview.decision.noneHeadline")}</span>
            )}
          </span>
        </div>
      </div>
      <div role="group" aria-label={t("admin-users:overview.period.label")} className={styles.periods}>
        {OVERVIEW_PERIODS.map((period) => (
          <button
            key={period}
            type="button"
            aria-pressed={period === days}
            className={period === days ? `${styles.period} ${styles.on}` : styles.period}
            onClick={() => {
              onDays(period);
            }}
          >
            {t(`admin-users:overview.period.d${period}`)}
          </button>
        ))}
      </div>
    </div>
  );
}
