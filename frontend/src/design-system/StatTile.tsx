/**
 * A dashboard number (`Main.dc.html` "بطاقة رقم"): caption, value, label and an optional amber
 * trend line. The value counts up once and always uses Latin digits (design: numbers take IBM
 * Plex Sans); screen readers hear only the final value.
 */
import { useLanguage } from "../i18n/useLanguage";
import { sparklinePoints } from "./sparkline";
import styles from "./StatTile.module.css";
import { useCountUp } from "./useCountUp";

interface StatTileProps {
  label: string;
  value: number;
  caption?: string;
  /** Recent values, oldest first; drawn when there are at least two. */
  trend?: readonly number[];
}

const SPARK_BOX = { width: 120, height: 30, pad: 3 };

/** Ink tile with the counting number shown and the final number read. */
export function StatTile({ label, value, caption, trend }: StatTileProps) {
  const { lang } = useLanguage();
  const shown = useCountUp(value);
  const format = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  const points = trend ? sparklinePoints(trend, SPARK_BOX) : "";
  return (
    <div className={styles.tile}>
      {caption ? <span className={styles.caption}>{caption}</span> : null}
      <strong className={styles.value}>
        <span aria-hidden="true" data-testid="stat-animated">
          {format.format(shown)}
        </span>
        <span className="visually-hidden">{format.format(value)}</span>
      </strong>
      <span className={styles.label}>{label}</span>
      {points ? (
        <svg className={styles.spark} viewBox={`0 0 ${SPARK_BOX.width} ${SPARK_BOX.height}`} preserveAspectRatio="none" aria-hidden="true">
          <polyline points={points} className={styles.line} vectorEffect="non-scaling-stroke" />
        </svg>
      ) : null}
    </div>
  );
}
