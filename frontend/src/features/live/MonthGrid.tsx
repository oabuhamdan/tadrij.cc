/**
 * The month as an ARIA grid (P08): weekday header, a button per day with its event chips.
 * One day is in the tab order (roving tabindex); arrows move by day and week (mirrored in
 * RTL), Home and End jump to the start and end of the week, Enter and Space pick the day.
 */
import { useRef, useState, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { monthTitle, weekdayNames } from "./calendarWords";
import { DayCell } from "./DayCell";
import styles from "./MonthGrid.module.css";
import { monthGrid, moveFocus, WEEK_LENGTH, type GridKey } from "./monthGrid";
import type { CalendarSession } from "./calendarSessions";

const GRID_KEYS: readonly string[] = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"];

interface MonthGridProps {
  month: string;
  today: string;
  selectedDay: number;
  /** Sessions by day key, in the display zone. */
  byDay: ReadonlyMap<string, CalendarSession[]>;
  pathSlugs: readonly string[];
  nowMs: number;
  onPick: (day: number) => void;
}

export function MonthGrid({ month, today, selectedDay, byDay, pathSlugs, nowMs, onPick }: MonthGridProps) {
  const { t } = useTranslation();
  const { lang, dir } = useLanguage();
  const [focused, setFocused] = useState(selectedDay);
  const gridRef = useRef<HTMLDivElement>(null);
  const cells = monthGrid(month);
  const rows = Array.from({ length: cells.length / WEEK_LENGTH }, (_, row) =>
    cells.slice(row * WEEK_LENGTH, (row + 1) * WEEK_LENGTH),
  );

  const onKeyDown = (event: KeyboardEvent) => {
    if (!GRID_KEYS.includes(event.key)) return;
    event.preventDefault();
    const next = moveFocus(focused, event.key as GridKey, dir === "rtl", month);
    setFocused(next);
    gridRef.current?.querySelector<HTMLButtonElement>(`[data-day="${next}"]`)?.focus();
  };

  return (
    <div
      ref={gridRef}
      role="grid"
      aria-label={t("live:calendar.gridLabel", { month: monthTitle(month, lang) })}
      className={styles.grid}
    >
      <div role="row" className={styles.row}>
        {weekdayNames(lang).map((name) => (
          <span key={name} role="columnheader" className={styles.weekday}>
            {name}
          </span>
        ))}
      </div>
      {rows.map((row, rowIndex) => (
        <div key={rowIndex} role="row" className={styles.row}>
          {row.map((cell, index) =>
            cell ? (
              <DayCell
                key={cell.key}
                day={cell.day}
                dayKey={cell.key}
                today={today}
                selected={cell.day === selectedDay}
                tabbable={cell.day === focused}
                sessions={byDay.get(cell.key) ?? []}
                pathSlugs={pathSlugs}
                nowMs={nowMs}
                onKeyDown={onKeyDown}
                onPick={() => {
                  setFocused(cell.day);
                  onPick(cell.day);
                }}
              />
            ) : (
              <span key={`blank-${index}`} role="gridcell" aria-hidden="true" className={styles.blank} />
            ),
          )}
        </div>
      ))}
    </div>
  );
}
