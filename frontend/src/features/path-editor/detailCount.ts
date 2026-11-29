/** How many of a resource's five details are filled, for the live ring while typing. Same rule as the server's `readiness.resource_detail_count`: about, a step, done-when, a link (main or extra), notes; a text counts only when both languages are filled. */
import { parseSteps } from "./stepLines";

export const DETAIL_TOTAL = 5;
/** A resource is complete at this many details (design note: `fullness >= 4`). */
export const COMPLETE_AT = 4;

interface Pair {
  ar: string;
  en: string;
}

export interface DetailInput {
  about: Pair;
  doneWhen: Pair;
  tip: Pair;
  stepsAr: string;
  stepsEn: string;
  /** The main link as typed; a project has none. */
  url: string;
  isProject: boolean;
  /** The extra links as typed. */
  linkUrls: readonly string[];
}

const filled = (pair: Pair): boolean => pair.ar.trim() !== "" && pair.en.trim() !== "";
const flag = (condition: boolean): number => (condition ? 1 : 0);

export function detailCount(input: DetailInput): number {
  const hasStep = parseSteps(input.stepsAr).length > 0 || parseSteps(input.stepsEn).length > 0;
  const hasMain = !input.isProject && input.url.trim() !== "";
  const hasLink = hasMain || input.linkUrls.some((url) => url.trim() !== "");
  return (
    flag(filled(input.about)) +
    flag(hasStep) +
    flag(filled(input.doneWhen)) +
    flag(hasLink) +
    flag(filled(input.tip))
  );
}
