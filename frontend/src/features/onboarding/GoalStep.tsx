/**
 * Question 1 (S01): which path the person wants, one card per live or coming-soon path plus "Not sure yet".
 * Field chips narrow the cards when more than one field is offered (spec "Any field").
 */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ErrorState, LoadingState } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { FieldChips } from "../fields/FieldChips";
import { ChoiceGroup } from "./ChoiceGroup";
import { fieldsOfGoals, goalsOfField, isOfferedGoal, type GoalPath } from "./goalFilter";
import { NOT_SURE } from "./onboardingFlow";
import styles from "./Question.module.css";
import { useGoals } from "./useGoals";

const NOT_SURE_MONOGRAM = "?";

interface GoalStepProps {
  value: string | null;
  onChange: (goal: string | null) => void;
}

export function GoalStep({ value, onChange }: GoalStepProps) {
  const { t } = useTranslation("onboarding");
  const goals = useGoals();
  const [field, setField] = useState<string | undefined>(undefined);
  const offered = goals.data;

  // A preselected path that is not offered (a draft or hand-edited carried link) is dropped.
  useEffect(() => {
    if (offered && value && value !== NOT_SURE && !isOfferedGoal(offered, value)) onChange(null);
  }, [offered, value, onChange]);

  return (
    <>
      <h1 className={styles.heading}>{t("goal.heading")}</h1>
      {goals.isPending ? <LoadingState label={t("goal.loading")} /> : null}
      {goals.isError ? (
        <ErrorState title={t("goal.error.title")} body={t("goal.error.body")} onRetry={() => void goals.refetch()} />
      ) : null}
      {offered ? (
        <GoalCards goals={offered} field={field} onField={setField} value={value} onChange={onChange} />
      ) : null}
    </>
  );
}

interface GoalCardsProps extends GoalStepProps {
  goals: GoalPath[];
  field: string | undefined;
  onField: (field: string | undefined) => void;
}

/** The chips (when more than one field) and the cards of the chosen field. */
function GoalCards({ goals, field, onField, value, onChange }: GoalCardsProps) {
  const { t } = useTranslation("onboarding");
  const fields = fieldsOfGoals(goals);
  const visible = goalsOfField(goals, field);
  const bySlug = new Map(goals.map((goal) => [goal.slug, goal]));
  const options = [...visible.map((goal) => goal.slug), NOT_SURE];
  return (
    <>
      {fields.length > 1 ? <FieldChips fields={fields} value={field} onChange={onField} /> : null}
      {goals.length === 0 ? <p className={styles.intro}>{t("goal.empty")}</p> : null}
      <ChoiceGroup
        label={t("goal.label")}
        options={options}
        value={value}
        onChange={onChange}
        layout="grid"
        renderOption={(slug) => {
          const goal = bySlug.get(slug);
          return goal ? <GoalCard goal={goal} selected={slug === value} /> : <NotSureCard selected={value === NOT_SURE} />;
        }}
      />
    </>
  );
}

/** One path as a goal: monogram of its title, title, field name, and the "Coming soon" tag. */
function GoalCard({ goal, selected }: { goal: GoalPath; selected: boolean }) {
  const { t } = useTranslation("onboarding");
  const title = useLocalized(goal.title);
  const fieldName = useLocalized(goal.field.name);
  return (
    <>
      <span className={`${styles.monogram} ${selected ? styles.monogramOn : ""}`} aria-hidden="true">
        {Array.from(title)[0]}
      </span>
      <strong className={styles.name}>{title}</strong>
      <span className={styles.note}>{fieldName}</span>
      {goal.status === "coming_soon" ? <span className={styles.tag}>{t("goal.comingSoon")}</span> : null}
    </>
  );
}

function NotSureCard({ selected }: { selected: boolean }) {
  const { t } = useTranslation("onboarding");
  return (
    <>
      <span className={`${styles.monogram} ${selected ? styles.monogramOn : ""}`} aria-hidden="true">
        {NOT_SURE_MONOGRAM}
      </span>
      <strong className={styles.name}>{t("goal.notSure")}</strong>
      <span className={styles.note}>{t("goal.notSureSub")}</span>
    </>
  );
}
