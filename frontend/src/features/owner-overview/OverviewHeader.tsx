/** O01 top row: the owner's greeting, the path line (title, status, review date) and the 7/30/90 day buttons. */
import { useTranslation } from "react-i18next";
import { useViewer } from "../../app/shell";
import { Avatar } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { useLanguage } from "../../i18n/useLanguage";
import { formatReviewDate } from "../roadmap-map/reviewDate";
import styles from "./OverviewHeader.module.css";
import { OVERVIEW_PERIODS, type Overview, type OverviewDays } from "./useOverview";

interface OverviewHeaderProps {
  /** Null until the numbers have loaded. */
  path: Overview["path"] | null;
  days: OverviewDays;
  onDays: (days: OverviewDays) => void;
}

/** The first word of a display name ("ليلى حدّاد" gives "ليلى"). */
function firstName(displayName: string): string {
  return displayName.trim().split(/\s+/)[0] ?? "";
}

function PathLine({ path }: { path: Overview["path"] }) {
  const { t } = useTranslation("owner-overview");
  const { lang } = useLanguage();
  const title = useLocalized(path.title);
  const status = t(`overview.path.status.${path.status}`);
  const date = path.last_reviewed_on ? formatReviewDate(path.last_reviewed_on, lang) : null;
  const text = date ? t("overview.path.lineReviewed", { title, status, date }) : t("overview.path.line", { title, status });
  return <span className={styles.lead}>{text}</span>;
}

export function OverviewHeader({ path, days, onDays }: OverviewHeaderProps) {
  const { t } = useTranslation("owner-overview");
  const { viewer } = useViewer();
  const name = viewer?.display_name ?? "";
  return (
    <div className={styles.head}>
      <div className={styles.who}>
        <Avatar name={name} size={52} decorative />
        <div className={styles.text}>
          <h1 className={styles.title}>{t("overview.greeting", { name: firstName(name) })}</h1>
          {path ? <PathLine path={path} /> : null}
        </div>
      </div>
      <div role="group" aria-label={t("overview.period.label")} className={styles.periods}>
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
            {t(`overview.period.d${period}`)}
          </button>
        ))}
      </div>
    </div>
  );
}
