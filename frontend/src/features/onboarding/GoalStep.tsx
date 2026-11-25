/** Question 1 (S01): what the person wants to become; six cards, "Coming soon" on the paths not open yet. */
import { useTranslation } from "react-i18next";
import { ChoiceGroup } from "./ChoiceGroup";
import styles from "./Question.module.css";
import { COMING_SOON_GOALS, GOALS, type Goal } from "./onboardingFlow";

const MONOGRAMS: Record<Goal, string> = {
  web: "</>",
  data: "SQL",
  mobile: "App",
  ui: "UI",
  cloud: "Cloud",
  unsure: "?",
};

interface GoalStepProps {
  value: Goal | null;
  onChange: (goal: Goal) => void;
}

export function GoalStep({ value, onChange }: GoalStepProps) {
  const { t } = useTranslation("onboarding");
  return (
    <>
      <h1 className={styles.heading}>{t("goal.heading")}</h1>
      <ChoiceGroup
        label={t("goal.label")}
        options={GOALS}
        value={value}
        onChange={onChange}
        layout="grid"
        renderOption={(goal) => (
          <>
            <span
              className={`${styles.monogram} ${goal === value ? styles.monogramOn : ""}`}
              aria-hidden="true"
            >
              {MONOGRAMS[goal]}
            </span>
            <strong className={styles.name}>{t(`goal.option.${goal}`)}</strong>
            <span className={styles.note}>
              {COMING_SOON_GOALS.includes(goal)
                ? t("goal.comingSoon")
                : t(`goal.sub.${goal}`)}
            </span>
          </>
        )}
      />
    </>
  );
}
