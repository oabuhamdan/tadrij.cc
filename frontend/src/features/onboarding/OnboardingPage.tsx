/**
 * S01, the onboarding flow at `/onboarding`: goal, experience and depth questions, then the
 * suggested path. Signed-out visitors go to sign-up; revisits start from the saved answers.
 * Design note `n_S01`: skip means Essentials; Next and Skip save through `PUT /api/onboarding`.
 */
import { useQueryClient } from "@tanstack/react-query";
import { useReducer, useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useSearchParams } from "react-router";
import {
  ACCOUNT_PATHS,
  HOME_PATH,
  ONBOARDING_PATH,
  PANEL_PATHS,
  usePageTitle,
  useViewer,
  VIEWER_QUERY_KEY,
} from "../../app/shell";
import { ApiError } from "../../api/ApiError";
import { Alert, Button, ButtonLink, LoadingState } from "../../design-system";
import { trackEvent } from "../analytics/tag";
import { withNext } from "../auth/safeNext";
import { parseCarriedRoute } from "./carriedRoute";
import { DepthStep } from "./DepthStep";
import { ExperienceStep } from "./ExperienceStep";
import { GoalStep } from "./GoalStep";
import { OnboardingLayout } from "./OnboardingLayout";
import { SuggestionStep } from "./SuggestionStep";
import {
  EMPTY_ANSWERS,
  flowReducer,
  goalForSave,
  hasAnswer,
  initialFlow,
  NOT_SURE,
  stepNumber,
  type Answers,
} from "./onboardingFlow";
import { useOnboardingState, type OnboardingState } from "./useOnboardingState";
import { useSaveOnboarding, type OnboardingForm } from "./useSaveOnboarding";

/** Guard: a visitor goes to sign-up, a signed-in account gets the flow. */
export function OnboardingPage() {
  const { t } = useTranslation("onboarding");
  const { status, viewer } = useViewer();
  const queryClient = useQueryClient();
  const [sessionEnded, setSessionEnded] = useState(false);
  usePageTitle(t("title"));
  // A 401 on save means the session ended: sign in again (the stale viewer is dropped so
  // sign-in does not send the person straight back here) and return to onboarding.
  if (sessionEnded)
    return (
      <Navigate replace to={withNext(ACCOUNT_PATHS.signIn, ONBOARDING_PATH)} />
    );
  if (status === "loading") return <LoadingState />;
  if (!viewer)
    return (
      <Navigate replace to={withNext(ACCOUNT_PATHS.signUp, ONBOARDING_PATH)} />
    );
  return (
    <SavedAnswers
      onSessionEnded={() => {
        queryClient.setQueryData(VIEWER_QUERY_KEY, { viewer: null });
        setSessionEnded(true);
      }}
    />
  );
}

/** Starts the flow from the saved answers (only asked for a signed-in account). */
function SavedAnswers({ onSessionEnded }: { onSessionEnded: () => void }) {
  const saved = useOnboardingState();
  const [searchParams] = useSearchParams();
  if (saved.isPending) return <LoadingState />;
  // A carried route (spec feature 4) beats the saved answers; the first question still shows.
  const carried = parseCarriedRoute(searchParams);
  const base: Answers = saved.data
    ? {
        goal: savedGoal(saved.data),
        experience: saved.data.experience,
        depth: saved.data.depth,
      }
    : EMPTY_ANSWERS;
  const answers: Answers = {
    ...base,
    goal: carried.path ?? base.goal,
    depth: carried.depth ?? base.depth,
  };
  return (
    <Flow
      initialAnswers={answers}
      carriedPath={carried.path}
      onSessionEnded={onSessionEnded}
    />
  );
}

/** The goal a revisit preselects: the saved path, or "Not sure yet" once the person answered past question 1 without one. */
function savedGoal(saved: OnboardingState): string | null {
  if (saved.goal !== null) return saved.goal;
  return saved.completed && saved.experience !== null ? NOT_SURE : null;
}

function formOf(answers: Answers, path: string | null): OnboardingForm {
  return {
    path,
    goal: goalForSave(answers.goal),
    experience: answers.experience,
    depth: answers.depth,
  };
}

function Flow({
  initialAnswers,
  carriedPath,
  onSessionEnded,
}: {
  initialAnswers: Answers;
  carriedPath: string | null;
  onSessionEnded: () => void;
}) {
  const { t } = useTranslation("onboarding");
  const [state, dispatch] = useReducer(
    flowReducer,
    initialAnswers,
    initialFlow,
  );
  const save = useSaveOnboarding();
  const { step, answers } = state;
  const saving = save.isPending;

  const submit = (form: OnboardingForm) => {
    save.mutate(form, {
      onSuccess: () => {
        dispatch({ type: "finish" });
      },
      onError: (error) => {
        if (error instanceof ApiError && error.status === 401) onSessionEnded();
      },
    });
  };
  const retry = () => {
    if (save.variables) submit(save.variables);
  };

  const onNext = () => {
    if (step === "depth") submit(formOf(answers, carriedPath));
    else dispatch({ type: "next" });
  };
  const onSkip = () => {
    submit(formOf(answers, carriedPath));
  };

  const questionStep = step !== "suggestion";
  const footer = questionStep ? (
    <>
      {save.isError ? (
        <Alert
          tone="error"
          title={t("saveError.title")}
          action={
            <Button size="md" variant="secondary" onClick={retry}>
              {t("saveError.retry")}
            </Button>
          }
        >
          {t("saveError.body")}
        </Alert>
      ) : null}
      <Button
        disabled={!hasAnswer(step, answers) || saving}
        aria-busy={saving}
        onClick={onNext}
      >
        {t("next")}
      </Button>
    </>
  ) : (
    <ButtonLink
      to={PANEL_PATHS.student.roadmap}
      arrow
      onClick={() => {
        trackEvent({ name: "start_path" });
      }}
    >
      {t("suggestion.start")}
    </ButtonLink>
  );

  return (
    <OnboardingLayout
      backTo={step === "goal" ? HOME_PATH : null}
      onBack={() => {
        dispatch({ type: "back" });
      }}
      onSkip={questionStep ? onSkip : null}
      skipDisabled={saving}
      step={stepNumber(step)}
      footer={footer}
    >
      {step === "goal" ? (
        <GoalStep
          value={answers.goal}
          onChange={(goal) => {
            dispatch({ type: "pick", answers: { goal } });
          }}
        />
      ) : null}
      {step === "experience" ? (
        <ExperienceStep
          value={answers.experience}
          onChange={(experience) => {
            dispatch({ type: "pick", answers: { experience } });
          }}
        />
      ) : null}
      {step === "depth" ? (
        <DepthStep
          goal={answers.goal}
          value={answers.depth}
          onChange={(depth) => {
            dispatch({ type: "pick", answers: { depth } });
          }}
        />
      ) : null}
      {step === "suggestion" ? (
        <SuggestionStep
          suggestion={save.data?.suggestion ?? null}
          depth={save.data?.depth ?? "essentials"}
        />
      ) : null}
    </OnboardingLayout>
  );
}
