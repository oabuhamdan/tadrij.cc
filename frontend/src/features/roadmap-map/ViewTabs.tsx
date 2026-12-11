/** Map / List tabs, plus "Missing in Arabic (N)" when the path has English-only resources. Arrow keys move between tabs (roving tabindex); the page shows the matching panel. */
import { useTranslation } from "react-i18next";
import type { KeyboardEvent } from "react";
import type { MapView } from "./useMapParams";
import styles from "./ViewTabs.module.css";

const BASE_VIEWS: readonly MapView[] = ["map", "list"];

interface ViewTabsProps {
  value: MapView;
  onChange: (view: MapView) => void;
  /** English-only resources of the path; the third tab shows only when above zero. */
  missingCount?: number;
}

export function ViewTabs({ value, onChange, missingCount = 0 }: ViewTabsProps) {
  const { t } = useTranslation();
  const views: readonly MapView[] = missingCount > 0 ? [...BASE_VIEWS, "missing"] : BASE_VIEWS;
  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const step = event.key === "Home" ? -views.length : event.key === "End" ? views.length : event.key === "ArrowLeft" ? -1 : 1;
    const index = views.indexOf(value);
    const next =
      event.key === "Home" ? views[0] : event.key === "End" ? views[views.length - 1] : views[(index + step + views.length) % views.length];
    if (!next) return;
    onChange(next);
    document.getElementById(`view-tab-${next}`)?.focus();
  };
  return (
    <div
      role="tablist"
      aria-label={t("roadmap-map:views.label")}
      className={styles.tabs}
    >
      {views.map((view) => (
        <button
          key={view}
          id={`view-tab-${view}`}
          type="button"
          role="tab"
          aria-selected={view === value}
          aria-controls="map-panel"
          tabIndex={view === value ? 0 : -1}
          className={`${styles.tab} ${view === value ? styles.on : ""}`}
          onKeyDown={onKeyDown}
          onClick={() => {
            onChange(view);
          }}
        >
          {view === "missing" ? t("roadmap-map:views.missing", { count: missingCount }) : t(`roadmap-map:views.${view}`)}
        </button>
      ))}
    </div>
  );
}
