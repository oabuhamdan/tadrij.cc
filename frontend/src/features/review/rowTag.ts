/** The small tag on a queue row: how long a waiting suggestion has waited, or the status of a snoozed or decided one. */
import type { TFunction } from "i18next";
import type { Language } from "../../i18n/language";
import { relativeAge } from "../contributions/relativeAge";
import type { ReviewItem } from "./reviewTypes";

export type RowTagTone = "age" | "good" | "warn" | "bad" | "neutral";

const TONES: Record<string, RowTagTone> = {
  accepted: "good",
  changes_requested: "warn",
  declined: "bad",
  duplicate: "neutral",
  snoozed: "neutral",
};

export function rowTag(item: ReviewItem, now: Date, lang: Language, t: TFunction<"review">): { text: string; tone: RowTagTone } {
  const tone = TONES[item.status];
  if (tone === undefined) {
    return { text: relativeAge(item.waiting_since, now, lang) ?? t("queue.sentNow"), tone: "age" };
  }
  return { text: t(`status.${item.status}`), tone };
}
