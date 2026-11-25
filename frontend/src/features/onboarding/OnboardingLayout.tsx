/**
 * S01's own frame: header (back, skip, language), progress, scrolling main and a footer for the
 * main action; one centred column up to 480 px, no site navbar or footer.
 */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { LanguageButton } from "../../app/shell";
import { ChevronBack } from "../../design-system";
import styles from "./OnboardingLayout.module.css";
import { StepProgress } from "./StepProgress";

interface OnboardingLayoutProps {
  /** Where Back goes when it is a link (the first question goes Home), else null with `onBack`. */
  backTo: string | null;
  onBack: () => void;
  /** "Skip for now" handler; null hides the button (the suggestion). */
  onSkip: (() => void) | null;
  skipDisabled: boolean;
  /** 1 to 3 on the questions, null on the suggestion. */
  step: number | null;
  footer: ReactNode;
  children: ReactNode;
}

export function OnboardingLayout({
  backTo,
  onBack,
  onSkip,
  skipDisabled,
  step,
  footer,
  children,
}: OnboardingLayoutProps) {
  const { t } = useTranslation("onboarding");
  return (
    <div className={styles.frame}>
      <header className={styles.header}>
        <div className={styles.row}>
          {backTo !== null ? (
            <Link to={backTo} className={styles.back} aria-label={t("back")}>
              <ChevronBack size={20} />
            </Link>
          ) : (
            <button
              type="button"
              className={styles.back}
              aria-label={t("back")}
              onClick={onBack}
            >
              <ChevronBack size={20} />
            </button>
          )}
          <span className={styles.spacer} />
          {onSkip ? (
            <button
              type="button"
              className={styles.skip}
              disabled={skipDisabled}
              onClick={onSkip}
            >
              {t("skip")}
            </button>
          ) : null}
          <LanguageButton look="header" />
        </div>
        {step !== null ? <StepProgress step={step} /> : null}
      </header>
      <main className={styles.main}>{children}</main>
      <footer className={styles.footer}>{footer}</footer>
    </div>
  );
}
