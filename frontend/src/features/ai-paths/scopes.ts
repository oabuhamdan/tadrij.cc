/** The scopes of an AI token (ADR 0018) as the chooser and the lists use them. */
import type { TokenIssueForm } from "./useAiTokens";

export type Scope = NonNullable<TokenIssueForm["scopes"]>[number];

/** Display order, weakest first. */
export const SCOPES: readonly Scope[] = ["paths:create", "paths:edit", "paths:publish", "paths:all"];

/** The message key part of a scope: `paths:edit` becomes `edit`. */
export function scopeName(scope: Scope): string {
  return scope.slice("paths:".length);
}

/** Reach only means something together with edit or publish (ADR 0018). */
export function reachAllowed(scopes: readonly Scope[]): boolean {
  return scopes.includes("paths:edit") || scopes.includes("paths:publish");
}

/** True when the choice lets the model change something live at once (edit, publish or reach). */
export function needsWarning(scopes: readonly Scope[]): boolean {
  return scopes.some((scope) => scope !== "paths:create");
}
