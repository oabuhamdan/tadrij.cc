/** The four key numbers of O01: label, counting value, change chip and sparkline (no target bar, no invented goals). */
import { useTranslation } from "react-i18next";
import { sparklinePoints } from "../../design-system/sparkline";
import { useCountUp } from "../../design-system/useCountUp";
import { changeLabel } from "./changeLabel";
import styles from "./KpiCards.module.css";
import { formatCount } from "./numberFormat";
import type { Overview, OverviewKpi } from "./useOverview";

type KpiKey = keyof Overview["kpis"];

/** Card order as the design lists them; `first_topic` is a percent of the cohort, the others are counts. */
const CARDS: readonly { key: KpiKey; percent: boolean }[] = [
  { key: "students", percent: false },
  { key: "active", percent: false },
  { key: "first_topic", percent: true },
  { key: "levels_finished", percent: false },
];

const SPARK_BOX = { width: 90, height: 30, pad: 3 };

export function KpiCards({ kpis }: { kpis: Overview["kpis"] }) {
  const { t } = useTranslation("owner-overview");
  return (
    <ul aria-label={t("overview.kpi.label")} className={styles.grid}>
      {CARDS.map((card) => (
        <KpiCard key={card.key} kpi={kpis[card.key]} label={t(`overview.kpi.${card.key}`)} percent={card.percent} />
      ))}
    </ul>
  );
}

interface KpiCardProps {
  kpi: OverviewKpi;
  label: string;
  percent: boolean;
}

/** One card; its label comes first in the reading order and screen readers hear the final value only. */
function KpiCard({ kpi, label, percent }: KpiCardProps) {
  const { t } = useTranslation("owner-overview");
  const shown = useCountUp(kpi.value);
  const change = changeLabel(kpi.change, kpi.change_kind, t("overview.kpi.pts"));
  const points = sparklinePoints(kpi.series, SPARK_BOX);
  const suffix = percent ? "%" : "";
  return (
    <li className={styles.card}>
      <span className={styles.top}>
        <span className={styles.label}>{label}</span>
        {change ? (
          <span className={change.negative ? `${styles.chip} ${styles.down}` : styles.chip}>
            <span dir="ltr" aria-hidden="true">
              {change.text}
            </span>
            <span className="visually-hidden">{t("overview.kpi.changeAria", { change: change.text })}</span>
          </span>
        ) : null}
      </span>
      <span className={styles.bottom}>
        <strong className={styles.value}>
          <span aria-hidden="true">
            {formatCount(shown)}
            {suffix}
          </span>
          <span className="visually-hidden">
            {formatCount(kpi.value)}
            {suffix}
          </span>
        </strong>
        {points ? (
          <svg className={styles.spark} viewBox={`0 0 ${SPARK_BOX.width} ${SPARK_BOX.height}`} preserveAspectRatio="none" aria-hidden="true">
            <polyline points={points} className={styles.line} vectorEffect="non-scaling-stroke" />
          </svg>
        ) : null}
      </span>
    </li>
  );
}
