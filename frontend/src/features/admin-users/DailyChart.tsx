/** The daily chart of A01: new accounts and lessons finished per day, with legend and a "Today" bubble. */
import { useTranslation } from "react-i18next";
import { formatDate } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./DailyChart.module.css";
import { CHART_BOX, chartLine, chartScale } from "./overviewChart";
import { formatCount } from "./numberFormat";
import { OverviewSection } from "./OverviewSection";
import type { Overview } from "./useOverview";

interface DailyChartProps {
  days: number;
  daily: Overview["daily"];
}

/** A calendar date ("2026-10-01") as "October 1": noon UTC keeps every zone on the same day. */
function useDayLabel() {
  const { lang } = useLanguage();
  return (date: string) => formatDate(toDate(Date.parse(`${date}T12:00:00Z`)), lang, "UTC");
}

export function DailyChart({ days, daily }: DailyChartProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const dayLabel = useDayLabel();
  const joined = daily.map((point) => point.joined);
  const lessons = daily.map((point) => point.lessons_finished);
  const scale = chartScale(joined, lessons);
  const joinedLine = chartLine(joined, scale.max);
  const lessonsLine = chartLine(lessons, scale.max);
  const first = daily[0];
  const middle = daily[Math.floor(daily.length / 2)];
  const today = daily[daily.length - 1];
  const ariaLabel = t("admin-users:overview.chart.aria", {
    days,
    joinedFirst: formatCount(first?.joined ?? 0),
    joinedLast: formatCount(today?.joined ?? 0),
    lessonsFirst: formatCount(first?.lessons_finished ?? 0),
    lessonsLast: formatCount(today?.lessons_finished ?? 0),
  });
  return (
    <OverviewSection
      title={t("admin-users:overview.chart.title")}
      className={styles.section}
      aside={
        <ul className={styles.legend}>
          <li>
            <span className={`${styles.swatch} ${styles.joined}`} aria-hidden="true" />
            {t("admin-users:overview.chart.legendJoined")}
          </li>
          <li>
            <span className={`${styles.swatch} ${styles.lessons}`} aria-hidden="true" />
            {t("admin-users:overview.chart.legendLessons")}
          </li>
        </ul>
      }
    >
      {/* Time runs left to right in both languages, so the picture does not mirror. */}
      <div className={styles.frame} dir="ltr">
        <svg viewBox={`0 0 ${CHART_BOX.width} ${CHART_BOX.height}`} role="img" aria-label={ariaLabel} className={styles.svg}>
          <g className={styles.grid}>
            {scale.ticks.map((tick) => (
              <path key={tick.value} d={`M${CHART_BOX.left} ${tick.y} L${CHART_BOX.right} ${tick.y}`} />
            ))}
          </g>
          <g className={styles.axis}>
            {scale.ticks.map((tick) => (
              <text key={tick.value} x={CHART_BOX.left - 6} y={tick.y + 4} textAnchor="end">
                {formatCount(tick.value)}
              </text>
            ))}
          </g>
          <path d={joinedLine.area} className={styles.area} />
          <path d={joinedLine.line} className={`${styles.line} ${styles.joinedLine}`} />
          <path d={lessonsLine.line} className={`${styles.line} ${styles.lessonsLine}`} />
          {joinedLine.last ? (
            <>
              <circle cx={joinedLine.last.x} cy={joinedLine.last.y} r="5" className={styles.dot} />
              <circle cx={joinedLine.last.x} cy={joinedLine.last.y} r="5" className={`${styles.dot} ${styles.ping}`} />
            </>
          ) : null}
          <g className={styles.axis}>
            <text x={CHART_BOX.left + 10} y="206">
              {first ? dayLabel(first.date) : ""}
            </text>
            <text x="310" y="206" textAnchor="middle">
              {middle ? dayLabel(middle.date) : ""}
            </text>
            <text x={CHART_BOX.right - 5} y="206" textAnchor="end">
              {t("admin-users:overview.chart.today")}
            </text>
          </g>
        </svg>
        {today ? (
          <span className={styles.bubble}>
            <span dir={lang === "ar" ? "rtl" : "ltr"}>
              {t("admin-users:overview.chart.bubble", { joined: formatCount(today.joined), lessons: formatCount(today.lessons_finished) })}
            </span>
          </span>
        ) : null}
      </div>
    </OverviewSection>
  );
}
