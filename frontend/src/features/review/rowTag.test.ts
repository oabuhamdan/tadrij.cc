import { describe, expect, it } from "vitest";
import { toDate } from "../../clock/clockSource";
import type { ReviewItem } from "./reviewTypes";
import { rowTag } from "./rowTag";

const NOW = toDate(Date.parse("2026-10-20T12:00:00Z"));
const t = ((key: string) => key) as never;

function item(status: string, waitingSince: string): ReviewItem {
  return { status, waiting_since: waitingSince } as ReviewItem;
}

describe("rowTag", () => {
  it("shows the wait for a waiting row and the status for the others", () => {
    expect(rowTag(item("in_review", "2026-10-18T12:00:00Z"), NOW, "en", t)).toEqual({ text: "2 days ago", tone: "age" });
    expect(rowTag(item("in_review", "2026-10-20T11:59:50Z"), NOW, "en", t)).toEqual({ text: "queue.sentNow", tone: "age" });
    expect(rowTag(item("declined", "2026-10-18T12:00:00Z"), NOW, "en", t)).toEqual({ text: "status.declined", tone: "bad" });
    expect(rowTag(item("snoozed", "2026-10-18T12:00:00Z"), NOW, "en", t)).toEqual({ text: "status.snoozed", tone: "neutral" });
  });
});
