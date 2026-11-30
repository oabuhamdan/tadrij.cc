/** Pure helpers for the goal cards: which fields get a chip and which goals a chip leaves visible. */
import type { components } from "../../api/schema";
import type { FieldLabel } from "../fields/fieldParam";

export type GoalPath = components["schemas"]["GoalPath"];

/** The distinct fields of `goals`, in the order they first appear. */
export function fieldsOfGoals(goals: readonly GoalPath[]): FieldLabel[] {
  const seen = new Map<string, FieldLabel>();
  for (const goal of goals) if (!seen.has(goal.field.slug)) seen.set(goal.field.slug, goal.field);
  return [...seen.values()];
}

/** The goals of one field, or all of them when `field` is undefined. */
export function goalsOfField(goals: readonly GoalPath[], field: string | undefined): GoalPath[] {
  return field === undefined ? [...goals] : goals.filter((goal) => goal.field.slug === field);
}

/** True when `slug` is one of the offered goals. */
export function isOfferedGoal(goals: readonly GoalPath[], slug: string): boolean {
  return goals.some((goal) => goal.slug === slug);
}
