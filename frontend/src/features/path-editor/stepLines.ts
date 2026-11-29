/** Steps of a resource as the form's textarea holds them: one per line. A leading "1." or "1)" is stripped, blank lines are dropped (spec: Feature 4, steps textarea). */

export const MAX_STEPS = 10;
export const MAX_STEP_LENGTH = 200;

const NUMBERING = /^\s*\d+[.)]\s*/;

/** The steps typed in a textarea, numbering removed, blank lines dropped. */
export function parseSteps(text: string): string[] {
  return text
    .split(/\r?\n/)
    .map((line) => line.replace(NUMBERING, "").trim())
    .filter((line) => line !== "");
}

/** The textarea's value for stored steps: one per line, no numbering. */
export function stepsText(steps: readonly string[]): string {
  return steps.join("\n");
}
