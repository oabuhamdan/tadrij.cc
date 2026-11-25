/** Question 2 (S01): how experienced the person is; three cards. */
import { useTranslation } from "react-i18next";
import { ChoiceGroup } from "./ChoiceGroup";
import styles from "./Question.module.css";
import { EXPERIENCES, type Experience } from "./onboardingFlow";

interface ExperienceStepProps {
  value: Experience | null;
  onChange: (experience: Experience) => void;
}

export function ExperienceStep({ value, onChange }: ExperienceStepProps) {
  const { t } = useTranslation("onboarding");
  return (
    <>
      <h1 className={styles.heading}>{t("experience.heading")}</h1>
      <ChoiceGroup
        label={t("experience.label")}
        options={EXPERIENCES}
        value={value}
        onChange={onChange}
        layout="list"
        renderOption={(level) => (
          <>
            <strong className={styles.nameLarge}>
              {t(`experience.option.${level}`)}
            </strong>
            <span className={styles.sentence}>
              {t(`experience.sub.${level}`)}
            </span>
          </>
        )}
      />
    </>
  );
}
