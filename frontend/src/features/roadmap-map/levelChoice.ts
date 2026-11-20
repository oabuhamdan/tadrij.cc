/**
 * Which level tab of a topic is open and what each tab says. A tab exists for every depth;
 * the depths the owner has not written yet are "coming soon" (design: `RoadmapMap` `tabs`).
 */
import { DEPTHS, type Depth } from "../../design-system";

export type TabStatus = "target" | "available" | "comingSoon";

/** The depth named by `?level=`, or null when absent or not a depth. */
export function parseLevel(value: string | null): Depth | null {
  return DEPTHS.find((depth) => depth === value) ?? null;
}

/** The open depth: the one asked for, else the try-out depth cut back to what the topic has. */
export function chosenDepth(
  requested: Depth | null,
  tryOut: Depth,
  available: number,
): Depth {
  if (requested) return requested;
  const index = Math.min(DEPTHS.indexOf(tryOut), Math.max(available - 1, 0));
  return DEPTHS[index] ?? "essentials";
}

/** What a tab says under its name; the try-out depth is "Your target" while it is written. */
export function tabStatus(
  depth: Depth,
  tryOut: Depth,
  available: number,
): TabStatus {
  if (DEPTHS.indexOf(depth) >= available) return "comingSoon";
  return depth === tryOut ? "target" : "available";
}
