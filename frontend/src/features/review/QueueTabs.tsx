/** The three queue tabs (waiting, snoozed, done) with their counts; arrow keys move between them. */
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import styles from "./QueueTabs.module.css";
import { QUEUE_TABS, type QueueTab } from "./reviewTypes";

interface QueueTabsProps {
  selected: QueueTab;
  counts: Record<QueueTab, number>;
  onSelect: (tab: QueueTab) => void;
}

export const queueTabId = (tab: QueueTab) => `queue-tab-${tab}`;
export const QUEUE_PANEL_ID = "queue-panel";

export function QueueTabs({ selected, counts, onSelect }: QueueTabsProps) {
  const { t } = useTranslation("review");

  function onKeyDown(event: KeyboardEvent, index: number): void {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (step === 0) return;
    // Arrow keys follow the screen, so in right-to-left the order is mirrored.
    const direction = document.documentElement.dir === "rtl" ? -step : step;
    const next = QUEUE_TABS[(index + direction + QUEUE_TABS.length) % QUEUE_TABS.length];
    if (next === undefined) return;
    event.preventDefault();
    onSelect(next);
    document.getElementById(queueTabId(next))?.focus();
  }

  return (
    <div role="tablist" aria-label={t("queue.tabs")} className={styles.tabs}>
      {QUEUE_TABS.map((tab, index) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={queueTabId(tab)}
          aria-selected={tab === selected}
          aria-controls={QUEUE_PANEL_ID}
          tabIndex={tab === selected ? 0 : -1}
          className={styles.tab}
          onClick={() => {
            onSelect(tab);
          }}
          onKeyDown={(event) => {
            onKeyDown(event, index);
          }}
        >
          {t(`queue.${tab}`)} <span className={styles.count}>{counts[tab]}</span>
        </button>
      ))}
    </div>
  );
}
