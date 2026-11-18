/**
 * A failed load (`StatesAR.dc.html`, "Error: the map could not load"): broken-trail picture,
 * title, body, "Try again" and an optional second way forward.
 */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "./Button";
import { BrokenTrailIllustration } from "./icons";
import styles from "./States.module.css";

interface ErrorStateProps {
  /** The screen's own copy ("The road broke for a moment"). */
  title: string;
  body?: string;
  /** Loads again (usually the query's `refetch`). */
  onRetry: () => void;
  retryLabel?: string;
  /** Another way forward, such as a secondary `Button` ("Show as a list"). */
  secondaryAction?: ReactNode;
  /** Heading level of the title in the page outline (2 by default). */
  headingLevel?: 2 | 3;
}

/** Announced at once (`role="alert"`); the retry button is always there. */
export function ErrorState({ title, body, onRetry, retryLabel, secondaryAction, headingLevel = 2 }: ErrorStateProps) {
  const { t } = useTranslation();
  const Heading = headingLevel === 3 ? "h3" : "h2";
  return (
    <div role="alert" className={styles.centered}>
      <BrokenTrailIllustration />
      <Heading className={styles.title}>{title}</Heading>
      {body ? <p className={styles.body}>{body}</p> : null}
      <div className={styles.actions}>
        <Button size="md" onClick={onRetry}>
          {retryLabel ?? t("design-system:retry")}
        </Button>
        {secondaryAction}
      </div>
    </div>
  );
}
