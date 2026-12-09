/** Reads a call's audit `target` ("topic:intro/level:2/resource:7") into labelled parts; anything else stays one raw part. */

export type TargetKind = "topic" | "level" | "resource";

export type TargetPart =
  { kind: TargetKind; value: string } | { kind: "raw"; value: string };

const KINDS: readonly string[] = ["topic", "level", "resource"];

/** The parts of a target in order; one unreadable segment makes the whole target raw text. */
export function parseTarget(target: string): TargetPart[] {
  const parts: TargetPart[] = [];
  for (const segment of target.split("/")) {
    const colon = segment.indexOf(":");
    const kind = segment.slice(0, colon);
    const value = segment.slice(colon + 1);
    if (colon < 1 || value === "" || !KINDS.includes(kind))
      return [{ kind: "raw", value: target }];
    parts.push({ kind: kind as TargetKind, value });
  }
  return parts;
}
