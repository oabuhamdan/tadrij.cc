/** The "In progress" / "Completed" tabs of S04 with true counts; arrows (mirrored in RTL), Home and End move focus and selection. */
import { useRef, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { depthAfterKey } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./CourseTabs.module.css";
import type { CourseStatus } from "./useMyCourses";

export const PANEL_ID = "my-courses-panel";
const TABS: CourseStatus[] = ["in_progress", "completed"];

interface CourseTabsProps {
  value: CourseStatus;
  onChange: (next: CourseStatus) => void;
  /** Undefined while the first answer is on its way: the tabs then show no number. */
  counts?: Record<CourseStatus, number>;
}

export function CourseTabs({ value, onChange, counts }: CourseTabsProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const next = depthAfterKey(event.key, TABS.indexOf(value), dir, [], TABS.length);
    if (next === null) return;
    event.preventDefault();
    const tab = TABS[next];
    if (!tab) return;
    buttons.current[next]?.focus();
    if (tab !== value) onChange(tab);
  };

  return (
    <div role="tablist" aria-label={t("my-courses:tabs.label")} className={styles.tabs}>
      {TABS.map((tab, index) => (
        <button
          key={tab}
          ref={(element) => {
            buttons.current[index] = element;
          }}
          type="button"
          role="tab"
          id={`my-courses-tab-${tab}`}
          aria-selected={tab === value}
          aria-controls={PANEL_ID}
          tabIndex={tab === value ? 0 : -1}
          onKeyDown={onKeyDown}
          className={styles.tab}
          onClick={() => {
            onChange(tab);
          }}
        >
          {counts
            ? t("my-courses:tabs.withCount", { label: t(`my-courses:tabs.${tab}`), count: counts[tab] })
            : t(`my-courses:tabs.${tab}`)}
        </button>
      ))}
    </div>
  );
}
