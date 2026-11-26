/** The four key numbers of A01 as a list: label, counting value, change chip and sparkline. */
import { useTranslation } from "react-i18next";
import { sparklinePoints } from "../../design-system/sparkline";
import { useCountUp } from "../../design-system/useCountUp";
import { deltaLabel } from "./deltaLabel";
import styles from "./KpiCards.module.css";
import { formatCount } from "./numberFormat";
import type { Overview, OverviewKpi } from "./useOverview";

type KpiKey = keyof Overview["kpis"];

/** Card order, label key and icon path (design: users, activity, check, video). */
const CARDS: readonly { key: KpiKey; labelKey: string; icon: string; dark?: boolean }[] = [
  { key: "accounts", labelKey: "accounts", dark: true, icon: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z" },
  { key: "joined", labelKey: "joined", icon: "M19 8v6M22 11h-6M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z" },
  { key: "courses_tracked", labelKey: "coursesTracked", icon: "M22 12h-4l-3 9L9 3l-3 9H2" },
  { key: "lessons_finished", labelKey: "lessonsFinished", icon: "M22 11.1V12a10 10 0 1 1-5.9-9.1M22 4L12 14l-3-3" },
];

const SPARK_BOX = { width: 120, height: 30, pad: 3 };

export function KpiCards({ kpis }: { kpis: Overview["kpis"] }) {
  const { t } = useTranslation();
  return (
    <ul aria-label={t("admin-users:overview.kpi.label")} className={styles.grid}>
      {CARDS.map((card) => (
        <KpiCard key={card.key} kpi={kpis[card.key]} label={t(`admin-users:overview.kpi.${card.labelKey}`)} icon={card.icon} dark={card.dark === true} />
      ))}
    </ul>
  );
}

interface KpiCardProps {
  kpi: OverviewKpi;
  label: string;
  icon: string;
  dark: boolean;
}

/** One card; its label comes first in the reading order, the value counts up once. */
function KpiCard({ kpi, label, icon, dark }: KpiCardProps) {
  const { t } = useTranslation();
  const shown = useCountUp(kpi.value);
  const delta = deltaLabel(kpi.change, kpi.change_is_percent);
  const points = sparklinePoints(kpi.series, SPARK_BOX);
  const chipClass = delta?.negative ? styles.down : dark ? styles.chipDark : styles.chip;
  return (
    <li className={dark ? `${styles.card} ${styles.dark}` : styles.card}>
      <span className={styles.label}>{label}</span>
      <div className={styles.top}>
        <span className={styles.icon} aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d={icon} />
          </svg>
        </span>
        {delta ? (
          <span className={`${styles.chipBase} ${chipClass}`}>
            <span dir="ltr" aria-hidden="true">
              {delta.text}
            </span>
            <span className="visually-hidden">
              {t(kpi.change_is_percent ? "admin-users:overview.kpi.changePercent" : "admin-users:overview.kpi.changeAbs", { delta: delta.text })}
            </span>
          </span>
        ) : null}
      </div>
      <strong className={styles.value}>
        <span aria-hidden="true">{formatCount(shown)}</span>
        <span className="visually-hidden">{formatCount(kpi.value)}</span>
      </strong>
      {points ? (
        <svg className={styles.spark} viewBox={`0 0 ${SPARK_BOX.width} ${SPARK_BOX.height}`} preserveAspectRatio="none" aria-hidden="true">
          <polyline points={points} className={`${styles.line} ${delta?.negative ? styles.lineDown : ""}`} vectorEffect="non-scaling-stroke" />
        </svg>
      ) : null}
    </li>
  );
}
