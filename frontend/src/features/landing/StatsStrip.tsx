/** The strip of real platform numbers (P01): open paths, stops mapped, trainers. Absent when the stats fail. */
import type { UseQueryResult } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { useCountUp } from "../../design-system/useCountUp";
import styles from "./StatsStrip.module.css";
import type { LandingStats } from "./useLandingStats";

const TILES = [
  { key: "openPaths", field: "live_paths", icon: "M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14" },
  { key: "stops", field: "stops", icon: "M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z" },
  { key: "trainers", field: "trainers", icon: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8" },
] as const;

export function StatsStrip({ query, showTrainers }: { query: UseQueryResult<LandingStats>; showTrainers: boolean }) {
  const { t } = useTranslation("landing");
  if (query.isError) return null;
  if (!query.data) {
    return (
      <section className={styles.strip} aria-busy="true" aria-label={t("stats.heading")}>
        <div className={styles.card} />
      </section>
    );
  }
  const stats = query.data;
  return (
    <section className={styles.strip} aria-label={t("stats.heading")}>
      <ul className={styles.card}>
        {TILES.filter((tile) => showTrainers || tile.key !== "trainers").map((tile) => (
          <li key={tile.key}>
            <LandingStat icon={tile.icon} value={stats[tile.field]} label={t(`stats.${tile.key}`, { count: stats[tile.field] })} />
          </li>
        ))}
      </ul>
    </section>
  );
}

interface LandingStatProps {
  icon: string;
  value: number;
  label: string;
}

/** An icon box, the counting number (final value read by screen readers) and its plural-aware label. */
function LandingStat({ icon, value, label }: LandingStatProps) {
  const { lang } = useLanguage();
  const shown = useCountUp(value);
  const format = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  return (
    <div className={styles.stat}>
      <span className={styles.icon} aria-hidden="true">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d={icon} />
        </svg>
      </span>
      <span className={styles.text}>
        <strong className={styles.value}>
          <span aria-hidden="true" data-testid="landing-stat-animated">
            {format.format(shown)}
          </span>
          <span className="visually-hidden">{format.format(value)}</span>
        </strong>
        <span className={styles.label}>{label}</span>
      </span>
    </div>
  );
}
