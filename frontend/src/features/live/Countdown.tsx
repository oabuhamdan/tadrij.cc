/**
 * The countdown boxes of a session, driven by the app clock (`useNow`): days, hours, minutes and
 * (in the hero) seconds while it is more than 10 minutes away, then "Starting soon", "Live now" or "Ended".
 */
import { useTranslation } from "react-i18next";
import { useNow } from "../../clock";
import { countdownAt, type CountdownParts } from "./countdown";
import styles from "./Countdown.module.css";

interface CountdownProps {
  startsAt: string;
  endsAt: string;
  hasRecording: boolean;
  /** "hero": four boxes on the dark card; "panel": three boxes on a white card. */
  variant: "hero" | "panel";
}

const UNITS = ["days", "hours", "minutes", "seconds"] as const;

const pad = (value: number) => String(value).padStart(2, "0");

/** "1 hour and 30 minutes left": the non-zero units, read by screen readers. */
function useSpokenLeft(parts: CountdownParts): string {
  const { t, i18n } = useTranslation();
  const spoken = UNITS.slice(0, 3)
    .filter((unit) => parts[unit] > 0)
    .map((unit) => t(`live:countdown.unit.${unit}`, { count: parts[unit] }));
  if (spoken.length === 0)
    spoken.push(t("live:countdown.unit.seconds", { count: parts.seconds }));
  const list = new Intl.ListFormat(i18n.language, {
    type: "conjunction",
  }).format(spoken);
  return t("live:countdown.aria", { left: list });
}

export function Countdown({
  startsAt,
  endsAt,
  hasRecording,
  variant,
}: CountdownProps) {
  const { t } = useTranslation();
  const now = useNow();
  const { phase, parts } = countdownAt(
    Date.parse(startsAt),
    Date.parse(endsAt),
    now.getTime(),
  );
  const spoken = useSpokenLeft(parts);
  const tone = variant === "hero" ? styles.hero : styles.panel;

  if (phase === "days" || phase === "hours") {
    const shown = variant === "hero" ? UNITS : UNITS.slice(0, 3);
    return (
      <div
        role="timer"
        aria-label={spoken}
        className={`${styles.boxes} ${tone}`}
        data-count={shown.length}
      >
        {shown.map((unit) => (
          <span key={unit} className={styles.box}>
            <strong className={styles.value}>{pad(parts[unit])}</strong>
            <span className={styles.label}>
              {t(`live:countdown.box.${unit}`)}
            </span>
          </span>
        ))}
      </div>
    );
  }
  if (phase === "soon") {
    return (
      <p role="timer" className={`${styles.message} ${tone}`}>
        {t("live:countdown.startingSoon")}
      </p>
    );
  }
  if (phase === "live") {
    return (
      <p role="timer" className={`${styles.message} ${tone}`}>
        <span className={styles.liveDot} aria-hidden="true" />
        {t("live:countdown.liveNow")}
      </p>
    );
  }
  return (
    <p className={`${styles.message} ${tone}`}>
      {hasRecording
        ? t("live:countdown.recordingAdded")
        : t("live:countdown.ended")}
    </p>
  );
}
