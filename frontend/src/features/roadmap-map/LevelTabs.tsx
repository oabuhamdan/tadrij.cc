/** One tab per depth with its status ("Your target", "Available", "Coming soon"). Arrow keys follow the reading direction (design-system depth rule); the choice goes to `?level=`. */
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { DEPTHS, depthAfterKey, type Depth } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./LevelTabs.module.css";
import { tabStatus } from "./levelChoice";

interface LevelTabsProps {
  chosen: Depth;
  tryOut: Depth;
  /** How many levels the topic has written, counting from Essentials. */
  available: number;
  onChange: (depth: Depth) => void;
}

export function LevelTabs({
  chosen,
  tryOut,
  available,
  onChange,
}: LevelTabsProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const next = depthAfterKey(event.key, DEPTHS.indexOf(chosen), dir);
    const depth = next === null ? undefined : DEPTHS[next];
    if (!depth) return;
    event.preventDefault();
    onChange(depth);
    document.getElementById(`level-tab-${depth}`)?.focus();
  };
  return (
    <div
      role="tablist"
      aria-label={t("roadmap-map:panel.levelLabel")}
      className={styles.tabs}
    >
      {DEPTHS.map((depth) => {
        const status = tabStatus(depth, tryOut, available);
        const on = depth === chosen;
        return (
          <button
            key={depth}
            id={`level-tab-${depth}`}
            type="button"
            role="tab"
            aria-selected={on}
            aria-controls="level-panel"
            tabIndex={on ? 0 : -1}
            className={`${styles.tab} ${on ? styles.on : ""} ${status === "comingSoon" ? styles.soon : ""}`}
            onKeyDown={onKeyDown}
            onClick={() => {
              onChange(depth);
            }}
          >
            <span className={styles.name}>
              {t(`design-system:depth.${depth}`)}
            </span>
            <span className={styles.status}>
              {t(`roadmap-map:panel.tabStatus.${status}`)}
            </span>
          </button>
        );
      })}
    </div>
  );
}
