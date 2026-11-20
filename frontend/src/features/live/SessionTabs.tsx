/** The Upcoming / Recordings tabs of P06; the chosen one is kept in the URL (`?tab=past`) by the page. */
import { useRef, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { depthAfterKey } from "../../design-system/depth";
import styles from "./SessionTabs.module.css";
import type { SessionWhen } from "./useLiveSessions";

export const PANEL_ID = "live-sessions-panel";
const TABS: SessionWhen[] = ["upcoming", "past"];

interface SessionTabsProps {
  value: SessionWhen;
  onChange: (next: SessionWhen) => void;
}

export function SessionTabs({ value, onChange }: SessionTabsProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);

  /** Roving tabindex: arrows (mirrored in RTL), Home and End move focus and selection together. */
  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const next = depthAfterKey(
      event.key,
      TABS.indexOf(value),
      dir,
      [],
      TABS.length,
    );
    if (next === null) return;
    event.preventDefault();
    const tab = TABS[next];
    if (!tab) return;
    buttons.current[next]?.focus();
    if (tab !== value) onChange(tab);
  };

  return (
    <div
      role="tablist"
      aria-label={t("live:tabs.label")}
      className={styles.tabs}
    >
      {TABS.map((tab, index) => (
        <button
          key={tab}
          ref={(element) => {
            buttons.current[index] = element;
          }}
          type="button"
          role="tab"
          id={`live-tab-${tab}`}
          aria-selected={tab === value}
          aria-controls={PANEL_ID}
          tabIndex={tab === value ? 0 : -1}
          onKeyDown={onKeyDown}
          className={styles.tab}
          onClick={() => {
            onChange(tab);
          }}
        >
          {t(`live:tabs.${tab}`)}
        </button>
      ))}
    </div>
  );
}
