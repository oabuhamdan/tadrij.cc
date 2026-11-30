/** The Courses and Live sessions tabs (A04); arrow keys move between them, mirrored in right-to-left. */
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import styles from "./ContentTabs.module.css";

export const CONTENT_TABS = ["courses", "lives"] as const;
export type ContentTab = (typeof CONTENT_TABS)[number];

export const tabId = (tab: ContentTab) => `content-tab-${tab}`;
export const PANEL_ID = "content-panel";

interface ContentTabsProps {
  selected: ContentTab;
  waiting: number | undefined;
  onSelect: (tab: ContentTab) => void;
}

/** The tablist; the Courses label carries the waiting count when there is one. */
export function ContentTabs({ selected, waiting, onSelect }: ContentTabsProps) {
  const { t } = useTranslation("admin-courses");

  function onKeyDown(event: KeyboardEvent, index: number): void {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (step === 0) return;
    const direction = document.documentElement.dir === "rtl" ? -step : step;
    const next = CONTENT_TABS[(index + direction + CONTENT_TABS.length) % CONTENT_TABS.length];
    if (next === undefined) return;
    event.preventDefault();
    onSelect(next);
    document.getElementById(tabId(next))?.focus();
  }

  return (
    <div role="tablist" aria-label={t("tabs.label")} className={styles.tabs}>
      {CONTENT_TABS.map((tab, index) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={tabId(tab)}
          aria-selected={tab === selected}
          aria-controls={PANEL_ID}
          tabIndex={tab === selected ? 0 : -1}
          className={styles.tab}
          onClick={() => {
            onSelect(tab);
          }}
          onKeyDown={(event) => {
            onKeyDown(event, index);
          }}
        >
          {tab === "courses" && waiting ? t("tabs.coursesWaiting", { count: waiting }) : t(`tabs.${tab}`)}
        </button>
      ))}
    </div>
  );
}
