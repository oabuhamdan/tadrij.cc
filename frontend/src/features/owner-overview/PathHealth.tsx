/** O01 "Path health, stop by stop": the trail of stops (a button each) and the selected stop's breakdown. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import { selectedStop, healthShape, type StopState } from "./healthShape";
import styles from "./PathHealth.module.css";
import { StopBreakdown } from "./StopBreakdown";
import type { StopHealth } from "./useOverview";

interface PathHealthProps {
  slug: string;
  stops: readonly StopHealth[];
  /** The `?stop=` value, if any. */
  selected: string | null;
  onSelect: (stop: string) => void;
}

const LEGEND: readonly StopState[] = ["good", "watch", "bad", "no_data"];

export function PathHealth({ slug, stops, selected, onSelect }: PathHealthProps) {
  const { t } = useTranslation("owner-overview");
  const current = selectedStop(stops, selected);
  const empty = stops.every((stop) => stop.state === "no_data");
  return (
    <section aria-labelledby="overview-health" className={styles.card}>
      <div className={styles.head}>
        <h2 id="overview-health" className={styles.title}>
          {t("overview.health.title")}
        </h2>
        <ul className={styles.legend} aria-hidden="true">
          {LEGEND.map((state) => (
            <li key={state} className={styles.legendItem}>
              <span className={`${styles.mark} ${styles[healthShape(state)]} ${styles[`tone_${state}`]}`} />
              {t(`overview.health.legend.${state}`)}
            </li>
          ))}
        </ul>
      </div>
      {empty ? <p className={styles.empty}>{t("overview.health.empty")}</p> : null}
      <div className={styles.scroll}>
        <ol aria-label={t("overview.health.trail")} className={styles.trail}>
          {stops.map((stop, index) => (
            <Stop key={stop.slug} stop={stop} last={index === stops.length - 1} on={stop.slug === current?.slug} onSelect={onSelect} />
          ))}
        </ol>
      </div>
      {current ? <StopBreakdown slug={slug} stop={current} /> : null}
    </section>
  );
}

interface StopProps {
  stop: StopHealth;
  last: boolean;
  on: boolean;
  onSelect: (stop: string) => void;
}

/** One stop: its shape and percent as a button (Tab and Enter select), its title and started count below. */
function Stop({ stop, last, on, onSelect }: StopProps) {
  const { t } = useTranslation("owner-overview");
  const title = useLocalized(stop.title);
  const noData = stop.state === "no_data";
  const aria = noData
    ? t("overview.health.stopNoDataAria", { title })
    : t("overview.health.stopAria", { title, percent: stop.essentials_share });
  return (
    <li className={styles.stop}>
      {last ? null : <span aria-hidden="true" className={styles.line} />}
      <button type="button" aria-pressed={on} aria-label={aria} onClick={() => { onSelect(stop.slug); }} className={on ? `${styles.button} ${styles.selected}` : styles.button}>
        <span aria-hidden="true" className={`${styles.shape} ${styles[healthShape(stop.state)]} ${styles[`tone_${stop.state}`]}`} />
        <span aria-hidden="true" className={`${styles.percent} ${styles[`text_${stop.state}`]}`}>
          {noData ? "–" : `${stop.essentials_share}%`}
        </span>
      </button>
      <strong className={styles.stopTitle}>{title}</strong>
      <span className={styles.count}>{t("overview.health.started", { count: stop.started })}</span>
    </li>
  );
}
