/** The facts list: when, duration, platform and the display zone. */
import { useTranslation } from "react-i18next";
import styles from "./SessionFacts.module.css";
import type { LiveSessionDetailData } from "./useLiveSession";
import { useSessionWords } from "./useSessionWords";
import { useZoneLabel } from "./zoneLabel";

export function SessionFacts({ session }: { session: LiveSessionDetailData }) {
  const { t } = useTranslation();
  const words = useSessionWords();
  const zone = useZoneLabel();
  const rows: [string, string][] = [
    [t("live:session.facts.when"), words.dateTime(session.starts_at)],
    [t("live:session.facts.duration"), words.duration(session.duration_minutes)],
    [t("live:session.facts.platform"), words.platform(session.platform)],
    [t("live:session.facts.zone"), zone],
  ];
  return (
    <dl className={styles.facts}>
      {rows.map(([label, value]) => (
        <div key={label} className={styles.row}>
          <dt className={styles.label}>{label}</dt>
          <dd className={styles.value}>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
