/** The top of the page: the status chip from the countdown phase, the title (`dir="auto"`) and the description. */
import { useTranslation } from "react-i18next";
import { useNow } from "../../clock";
import { useLocalized } from "../../i18n/localized";
import { countdownAt } from "./countdown";
import styles from "./SessionHeader.module.css";
import type { LiveSessionDetailData } from "./useLiveSession";

/** The chip text: "Upcoming · in 2 days", "Today", "Live now" or "Ended". */
function useStatusLabel(session: LiveSessionDetailData): string {
  const { t } = useTranslation();
  const now = useNow().getTime();
  const { phase, parts } = countdownAt(
    Date.parse(session.starts_at),
    Date.parse(session.ends_at),
    now,
  );
  if (phase === "days")
    return t("live:session.status.inDays", { count: parts.days });
  if (phase === "hours" || phase === "soon")
    return t("live:session.status.today");
  return t(`live:session.status.${phase}`);
}

export function SessionHeader({ session }: { session: LiveSessionDetailData }) {
  const title = useLocalized(session.title);
  const description = useLocalized(
    session.description ?? { ar: "", en: "" },
  );
  const label = useStatusLabel(session);
  return (
    <header className={styles.header}>
      <span className={styles.chip}>{label}</span>
      <h1 dir="auto" className={styles.title}>
        {title}
      </h1>
      {session.description ? (
        <p className={styles.description}>{description}</p>
      ) : null}
    </header>
  );
}
