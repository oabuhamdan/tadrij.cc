/** The ending (S01 step 5): the suggested path; the drawn preview and owner row arrive with the suggestion feature. */
import { useTranslation } from "react-i18next";
import { ButtonLink, EmptyState } from "../../design-system";
import { PUBLIC_PATHS } from "../../app/shell";
import { useLocalized } from "../../i18n/localized";
import type { OnboardingResult } from "./useSaveOnboarding";
import styles from "./Question.module.css";

type Suggestion = NonNullable<OnboardingResult["suggestion"]>;

function Suggested({ suggestion }: { suggestion: Suggestion }) {
  const { t } = useTranslation("onboarding");
  const title = useLocalized(suggestion.title);
  return (
    <>
      <span className={styles.footnote}>{t("suggestion.label")}</span>
      <h1 className={styles.heading}>{title}</h1>
    </>
  );
}

export function SuggestionStep({
  suggestion,
}: {
  suggestion: OnboardingResult["suggestion"];
}) {
  const { t } = useTranslation("onboarding");
  if (suggestion) return <Suggested suggestion={suggestion} />;
  return (
    <EmptyState
      title={t("suggestion.noneTitle")}
      body={t("suggestion.noneBody")}
      headingLevel={1}
      primaryAction={
        <ButtonLink to={PUBLIC_PATHS.roadmaps}>
          {t("suggestion.browse")}
        </ButtonLink>
      }
    />
  );
}
