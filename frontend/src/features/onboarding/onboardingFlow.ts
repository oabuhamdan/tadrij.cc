/**
 * The onboarding steps as a pure reducer (spec feature 2): three questions, then the suggestion.
 * Saving and leaving to Home are the page's job; this only decides which step is shown and keeps
 * the answers, so Back never loses a choice.
 */
import type { components } from "../../api/schema";
import type { Depth } from "../../design-system";

export type Goal = components["schemas"]["Goal"];
export type Experience = components["schemas"]["Experience"];

export const GOALS = [
  "web",
  "data",
  "mobile",
  "ui",
  "cloud",
  "unsure",
] as const satisfies readonly Goal[];
export const EXPERIENCES = [
  "beginner",
  "some",
  "intermediate",
] as const satisfies readonly Experience[];

/** Goals whose path is not live yet (design note `n_S01`: "Coming soon"). */
export const COMING_SOON_GOALS: readonly Goal[] = ["mobile", "ui", "cloud"];

export type Step = "goal" | "experience" | "depth" | "suggestion";
export const QUESTION_STEPS = ["goal", "experience", "depth"] as const;

export interface Answers {
  goal: Goal | null;
  experience: Experience | null;
  /** null while the depth question is unanswered (saved as Essentials, note `n_S01`). */
  depth: Depth | null;
}

export interface FlowState {
  step: Step;
  answers: Answers;
}

export type FlowAction =
  | { type: "pick"; answers: Partial<Answers> }
  | { type: "next" }
  | { type: "back" }
  | { type: "finish" };

export const EMPTY_ANSWERS: Answers = {
  goal: null,
  experience: null,
  depth: null,
};

export function initialFlow(answers: Answers = EMPTY_ANSWERS): FlowState {
  return { step: "goal", answers };
}

/** True when the question of `step` has an answer, so Next may move on. */
export function hasAnswer(step: Step, answers: Answers): boolean {
  if (step === "goal") return answers.goal !== null;
  if (step === "experience") return answers.experience !== null;
  if (step === "depth") return answers.depth !== null;
  return true;
}

/** The depth saved for these answers: the pick, else Essentials (skip = Essentials). */
export function effectiveDepth(answers: Answers): Depth {
  return answers.depth ?? "essentials";
}

/** 1-based number of a question step for "Step n of 3"; null on the suggestion. */
export function stepNumber(step: Step): number | null {
  const index = QUESTION_STEPS.findIndex((question) => question === step);
  return index < 0 ? null : index + 1;
}

/** Next moves goal -> experience -> depth only with an answer; the depth step saves instead (page). */
export function flowReducer(state: FlowState, action: FlowAction): FlowState {
  switch (action.type) {
    case "pick":
      return { ...state, answers: { ...state.answers, ...action.answers } };
    case "next":
      if (!hasAnswer(state.step, state.answers)) return state;
      if (state.step === "goal") return { ...state, step: "experience" };
      if (state.step === "experience") return { ...state, step: "depth" };
      return state;
    case "back":
      if (state.step === "suggestion") return { ...state, step: "depth" };
      if (state.step === "depth") return { ...state, step: "experience" };
      if (state.step === "experience") return { ...state, step: "goal" };
      return state;
    case "finish":
      return { ...state, step: "suggestion" };
  }
}
