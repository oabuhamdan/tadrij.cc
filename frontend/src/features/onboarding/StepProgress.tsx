/** Three bars and "Step n of 3" (S01 shows four bars for three questions; decision in the spec). */
import { useTranslation } from "react-i18next";
import styles from "./OnboardingLayout.module.css";
import { QUESTION_STEPS } from "./onboardingFlow";

export function StepProgress({ step }: { step: number }) {
  const { t } = useTranslation("onboarding");
  return (
    <div className={styles.progress}>
      <div className={styles.bars} aria-hidden="true">
        {QUESTION_STEPS.map((name, index) => (
          <span
            key={name}
            className={`${styles.bar} ${index < step ? styles.barOn : ""}`}
          />
        ))}
      </div>
      <span className={styles.stepText}>
        {t("progress", { n: step, total: QUESTION_STEPS.length })}
      </span>
    </div>
  );
}
