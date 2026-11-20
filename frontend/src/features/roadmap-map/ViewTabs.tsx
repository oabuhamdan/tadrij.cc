/** Map / List tabs. Arrow keys move between the two tabs (roving tabindex); the page shows the matching panel. */
import { useTranslation } from "react-i18next";
import type { KeyboardEvent } from "react";
import type { MapView } from "./useMapParams";
import styles from "./ViewTabs.module.css";

const VIEWS: readonly MapView[] = ["map", "list"];

interface ViewTabsProps {
  value: MapView;
  onChange: (view: MapView) => void;
}

export function ViewTabs({ value, onChange }: ViewTabsProps) {
  const { t } = useTranslation();
  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const next = VIEWS.find((view) => view !== value) ?? value;
    onChange(next);
    document.getElementById(`view-tab-${next}`)?.focus();
  };
  return (
    <div
      role="tablist"
      aria-label={t("roadmap-map:views.label")}
      className={styles.tabs}
    >
      {VIEWS.map((view) => (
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
          {t(`roadmap-map:views.${view}`)}
        </button>
      ))}
    </div>
  );
}
