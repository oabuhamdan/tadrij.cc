/** S02 "This week's goal": hours radiogroup (saves at once), blocks for the goal and the status message. */
import { useRef, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { depthAfterKey } from "../../design-system";
import { useCountUp } from "../../design-system/useCountUp";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./WeeklyGoalCard.module.css";
import { GOAL_CHOICES, useWeeklyGoal, type GoalHours, type WeeklyData } from "./useWeeklyGoal";
import { weeklyProgress } from "./weeklyProgress";

export function WeeklyGoalCard({ weekly }: { weekly: WeeklyData }) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const save = useWeeklyGoal();
  const radios = useRef<(HTMLButtonElement | null)[]>([]);
  const goal = weekly.goal_hours;
  const { learned, left } = weeklyProgress(weekly.learned_minutes, goal);
  const shown = useCountUp(learned);

  const choose = (hours: GoalHours) => {
    if (hours !== goal) save.mutate(hours);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const from = radios.current.indexOf(event.currentTarget);
    const next = depthAfterKey(event.key, from, dir, [], GOAL_CHOICES.length);
    if (next === null) return;
    event.preventDefault();
    radios.current[next]?.focus();
    const hours = GOAL_CHOICES[next];
    if (hours) choose(hours);
  };

  const say = (hoursLearned: number) =>
    left === 0
      ? t("dashboard:weekly.reached")
      : `${t("dashboard:weekly.learned", { count: hoursLearned, goal })} ${t("dashboard:weekly.left", { count: left })}`;

  return (
    <section className={styles.card} aria-labelledby="dashboard-weekly">
      <h2 id="dashboard-weekly" className={styles.heading}>{t("dashboard:weekly.title")}</h2>
      <div role="radiogroup" aria-label={t("dashboard:weekly.label")} className={styles.group}>
        {GOAL_CHOICES.map((hours, index) => {
          const checked = hours === goal;
          return (
            <button
              key={hours}
              ref={(element) => {
                radios.current[index] = element;
              }}
              type="button"
              role="radio"
              aria-checked={checked}
              tabIndex={checked ? 0 : -1}
              className={`${styles.radio} ${checked ? styles.checked : ""}`}
              onKeyDown={onKeyDown}
              onClick={() => choose(hours)}
            >
              {t("dashboard:weekly.hours", { count: hours })}
            </button>
          );
        })}
      </div>
      <div aria-hidden="true" className={styles.blocks}>
        {Array.from({ length: goal }, (_, index) => (
          <span key={index} className={`${styles.block} ${index < learned ? styles.blockOn : ""}`} />
        ))}
      </div>
      <span role="status" className="visually-hidden">{say(learned)}</span>
      <span aria-hidden="true" className={styles.message}>{say(shown)}</span>
    </section>
  );
}
