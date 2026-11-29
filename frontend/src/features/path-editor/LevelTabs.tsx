/** The three level tabs of a topic (design O03): stripes, depth name and a state chip each; arrow keys move between them in reading order. */
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { DEPTHS, depthAfterKey } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./LevelTabs.module.css";
import { DEPTH_NUMBERS, type Depth, type LevelEdit } from "./levelRules";
import { Stripes } from "./Stripes";

export const levelTabId = (depth: Depth) => `level-tab-${depth}`;
export const LEVEL_PANEL_ID = "level-panel";

interface LevelTabsProps {
  levels: readonly LevelEdit[];
  selected: Depth;
  onSelect: (depth: Depth) => void;
}

export function LevelTabs({ levels, selected, onSelect }: LevelTabsProps) {
  const { t } = useTranslation("path-editor");
  const { dir } = useLanguage();

  function onKeyDown(event: KeyboardEvent, depth: Depth): void {
    const index = depthAfterKey(event.key, depth - 1, dir);
    const next = index === null ? undefined : DEPTH_NUMBERS[index];
    if (next === undefined) return;
    event.preventDefault();
    onSelect(next);
    document.getElementById(levelTabId(next))?.focus();
  }

  return (
    <div role="tablist" aria-label={t("level.tabsLabel")} className={styles.tabs}>
      {DEPTH_NUMBERS.map((depth) => {
        const level = levels.find((item) => item.depth === depth);
        const state = level?.state ?? "unavailable";
        const on = depth === selected;
        return (
          <button
            key={depth}
            type="button"
            role="tab"
            id={levelTabId(depth)}
            aria-selected={on}
            aria-controls={LEVEL_PANEL_ID}
            tabIndex={on ? 0 : -1}
            className={styles.tab}
            onClick={() => {
              onSelect(depth);
            }}
            onKeyDown={(event) => {
              onKeyDown(event, depth);
            }}
          >
            <Stripes written={depth} />
            <strong className={styles.name}>{t(`design-system:depth.${DEPTHS[depth - 1] ?? "essentials"}`)}</strong>
            <span className={`${styles.chip} ${styles[state]}`}>{t(`level.state.${state}`)}</span>
          </button>
        );
      })}
    </div>
  );
}
