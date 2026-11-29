/** The strip of up to five stops around the current one; clicking a stop only selects it. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import { CountUpPercent } from "./CountUpPercent";
import styles from "./StopStrip.module.css";
import type { StopData } from "./useDashboard";

interface StopStripProps {
  stops: StopData[];
  selected: number;
  onSelect: (index: number) => void;
}

function Mark({ stop, index }: { stop: StopData; index: number }) {
  if (stop.state === "done") return <span aria-hidden="true">{"✓"}</span>;
  if (stop.state === "current" && stop.percent !== null) return <CountUpPercent value={stop.percent} />;
  return <span aria-hidden="true">{index + 1}</span>;
}

function Stop({ stop, index, on, last, onSelect }: { stop: StopData; index: number; on: boolean; last: boolean; onSelect: () => void }) {
  const title = useLocalized(stop.title);
  const shortTitle = useLocalized(stop.short_title);
  return (
    <li className={styles.stop}>
      {last ? null : <span aria-hidden="true" className={`${styles.line} ${stop.state === "done" ? styles.lineDone : ""}`} />}
      <button
        type="button"
        aria-pressed={on}
        className={`${styles.mark} ${styles[stop.state]} ${on ? styles.on : ""}`}
        onClick={onSelect}
      >
        <Mark stop={stop} index={index} />
        <span className="visually-hidden">{title}</span>
      </button>
      <span className={`${styles.label} ${on ? styles.labelOn : ""}`}>{shortTitle}</span>
    </li>
  );
}

export function StopStrip({ stops, selected, onSelect }: StopStripProps) {
  const { t } = useTranslation();
  return (
    <ol aria-label={t("dashboard:continue.stops")} className={styles.strip} style={{ gridTemplateColumns: `repeat(${stops.length}, minmax(0, 1fr))` }}>
      {stops.map((stop, index) => (
        <Stop key={stop.slug} stop={stop} index={index} on={index === selected} last={index === stops.length - 1} onSelect={() => { onSelect(index); }} />
      ))}
    </ol>
  );
}
