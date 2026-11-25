/** One day of the grid: a button with the day number and a chip (a dot on phones) per session. */
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { formatTime, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { useLanguage } from "../../i18n/useLanguage";
import { chipTitle, dayTitle } from "./calendarWords";
import { colourSlot, hasEnded, type CalendarSession } from "./calendarSessions";
import styles from "./DayCell.module.css";

interface DayCellProps {
  day: number;
  dayKey: string;
  today: string;
  selected: boolean;
  tabbable: boolean;
  sessions: CalendarSession[];
  pathSlugs: readonly string[];
  nowMs: number;
  onPick: () => void;
  onKeyDown: (event: KeyboardEvent) => void;
}

export function DayCell({ day, dayKey, today, selected, tabbable, sessions, pathSlugs, nowMs, onPick, onKeyDown }: DayCellProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const isToday = dayKey === today;
  const isPast = dayKey < today;
  const date = dayTitle(dayKey, lang);
  const label = sessions.length ? t("live:calendar.dayWithSessions", { date, count: sessions.length }) : date;

  return (
    <span role="gridcell" className={`${styles.cell} ${selected ? styles.selected : ""}`}>
      <button
        type="button"
        data-day={day}
        tabIndex={tabbable ? 0 : -1}
        aria-pressed={selected}
        aria-label={label}
        className={`${styles.day} ${isToday ? styles.today : isPast ? styles.past : ""}`}
        onClick={onPick}
        onKeyDown={onKeyDown}
      >
        {day}
      </button>
      <span aria-hidden="true" className={styles.events}>
        {sessions.map((session) => {
          const ended = hasEnded(session, nowMs);
          const slot = colourSlot(session, pathSlugs) === 1 ? styles.slotB : styles.slotA;
          return (
            <span key={session.slug} className={`${styles.chip} ${ended ? styles.ended : slot}`}>
              <bdi className={styles.chipText}>
                {formatTime(toDate(Date.parse(session.starts_at)), lang, zone)} {chipTitle(session.title[lang])}
              </bdi>
            </span>
          );
        })}
      </span>
    </span>
  );
}
