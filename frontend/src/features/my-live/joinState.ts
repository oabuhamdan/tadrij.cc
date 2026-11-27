/**
 * Where a registered session stands for the Join action (ticket 04): the link opens 10 minutes
 * before the start (`join_opens_at`) and closes at the end. Pure, in epoch milliseconds.
 */
export type JoinState = "waiting" | "open" | "over";

/** "waiting" before `opensMs`, "open" until the end instant, then "over". */
export function joinStateAt(
  opensMs: number,
  endsMs: number,
  nowMs: number,
): JoinState {
  if (nowMs >= endsMs) return "over";
  return nowMs >= opensMs ? "open" : "waiting";
}

/** The list answered before the window opened, so the join link is still missing: refetch once. */
export function joinLinkDue(state: JoinState, joinUrl: string | null): boolean {
  return state === "open" && joinUrl === null;
}
