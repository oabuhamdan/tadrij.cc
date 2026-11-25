/** Question 3 (S01): how deep to go; cards with a three-segment ring and the hours of the path ahead. */
import { useTranslation } from "react-i18next";
import { DEPTHS, type Depth } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { ChoiceGroup } from "./ChoiceGroup";
import { DepthRing } from "./DepthRing";
import styles from "./Question.module.css";
import type { Goal } from "./onboardingFlow";
import { usePathHours } from "./usePathHours";

interface DepthStepProps {
  goal: Goal | null;
  value: Depth | null;
  onChange: (depth: Depth) => void;
}

export function DepthStep({ goal, value, onChange }: DepthStepProps) {
  const { t } = useTranslation("onboarding");
  const { t: tShared } = useTranslation("design-system");
  const { lang } = useLanguage();
  const hours = usePathHours(goal);
  const number = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  return (
    <>
      <h1 className={styles.heading}>{t("depth.heading")}</h1>
      <p className={styles.intro}>{t("depth.intro")}</p>
      <ChoiceGroup
        label={t("depth.label")}
        options={DEPTHS}
        value={value}
        onChange={onChange}
        layout="list"
        renderOption={(depth) => (
          <span className={styles.depthRow}>
            <DepthRing filled={DEPTHS.indexOf(depth) + 1} />
            <span className={styles.depthText}>
              <strong className={styles.nameLarge}>
                {tShared(`depth.${depth}`)}
              </strong>
              <span className={styles.sentence}>{t(`depth.sub.${depth}`)}</span>
            </span>
            {hours ? (
              <span className={styles.hours}>
                {t("depth.hours", { hours: number.format(hours[depth]) })}
              </span>
            ) : null}
          </span>
        )}
      />
      <p className={styles.footnote}>{t("depth.footnote")}</p>
    </>
  );
}
