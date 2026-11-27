/** The two section tabs of O03 ("Topics and content", "Path links") with their counts; arrow keys move between them. */
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import styles from "./EditorTabs.module.css";

export const EDITOR_TABS = ["content", "links"] as const;
export type EditorTab = (typeof EDITOR_TABS)[number];

/** The `?tab=` value, or "content" when missing or unknown. */
export function parseTab(value: string | null): EditorTab {
  return EDITOR_TABS.find((tab) => tab === value) ?? "content";
}

interface EditorTabsProps {
  selected: EditorTab;
  counts: Record<EditorTab, number>;
  onSelect: (tab: EditorTab) => void;
}

export const tabId = (tab: EditorTab) => `editor-tab-${tab}`;
export const panelId = (tab: EditorTab) => `editor-panel-${tab}`;

export function EditorTabs({ selected, counts, onSelect }: EditorTabsProps) {
  const { t } = useTranslation("path-editor");

  function onKeyDown(event: KeyboardEvent, index: number): void {
    // Two tabs: either arrow moves to the other one, whatever the reading direction.
    if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
    const next = EDITOR_TABS[(index + 1) % EDITOR_TABS.length];
    if (next === undefined) return;
    onSelect(next);
    document.getElementById(tabId(next))?.focus();
  }

  return (
    <div role="tablist" aria-label={t("tabs.label")} className={styles.tabs}>
      {EDITOR_TABS.map((tab, index) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={tabId(tab)}
          aria-selected={tab === selected}
          aria-controls={panelId(tab)}
          tabIndex={tab === selected ? 0 : -1}
          className={styles.tab}
          onClick={() => {
            onSelect(tab);
          }}
          onKeyDown={(event) => {
            onKeyDown(event, index);
          }}
        >
          {t(`tabs.${tab}`)}
          <span className={styles.count}>{counts[tab]}</span>
        </button>
      ))}
    </div>
  );
}
