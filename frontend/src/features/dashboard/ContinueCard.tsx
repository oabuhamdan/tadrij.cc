/** The dark "Continue" card: path, target, the stop strip with the selected stop's text, and the amber button. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./ContinueCard.module.css";
import { roadmapLink } from "./roadmapLink";
import { StopStrip } from "./StopStrip";
import type { FocusData } from "./useDashboard";

/** The stop shown first: the current one, else the first one still ahead, else the last. */
function initialStop(stops: FocusData["stops"]): number {
  const current = stops.findIndex((stop) => stop.state === "current");
  if (current >= 0) return current;
  const next = stops.findIndex((stop) => stop.state === "next");
  return next >= 0 ? next : Math.max(stops.length - 1, 0);
}

export function ContinueCard({ focus }: { focus: FocusData }) {
  const { t } = useTranslation();
  const [selected, setSelected] = useState(() => initialStop(focus.stops));
  const pathTitle = useLocalized(focus.path.title);
  const stop = focus.stops[selected];
  const stopTitle = useLocalized(stop?.title ?? { ar: "", en: "" });
  const stopText = useLocalized(stop?.description ?? { ar: "", en: "" });
  const href = focus.next
    ? roadmapLink(focus.path.slug, focus.next.slug, focus.next.depth)
    : roadmapLink(focus.path.slug);
  return (
    <section aria-label={t("dashboard:continue.label")} className={styles.card}>
      <div className={styles.top}>
        <div className={styles.text}>
          <span className={styles.target}>
            {t("dashboard:continue.target", { path: pathTitle, depth: t(`design-system:depth.${focus.effective_target}`) })}
          </span>
          <strong className={styles.stopTitle} aria-live="polite">{stopTitle}</strong>
          <span className={styles.stopText}>{stop?.description ? stopText : t(`dashboard:continue.state.${stop?.state ?? "later"}`)}</span>
        </div>
        <ButtonLink to={href} variant="accent" size="lg">
          {t("dashboard:continue.button")}
        </ButtonLink>
      </div>
      {focus.stops.length > 0 ? <StopStrip stops={focus.stops} selected={selected} onSelect={setSelected} /> : null}
    </section>
  );
}
