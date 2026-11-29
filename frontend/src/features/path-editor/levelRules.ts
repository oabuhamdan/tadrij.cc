/** Pure rules of the level form, mirroring the server's (`levels_schemas`): summary 1..300, hours 1..500, checklist up to 10 lines of 1..200. */
import type { components } from "../../api/schema";

export type LevelEdit = components["schemas"]["LevelEdit"];
export type LevelBody = components["schemas"]["LevelBody"];
export type LevelState = LevelEdit["state"];
export type Depth = LevelEdit["depth"];

export const DEPTH_NUMBERS: readonly Depth[] = [1, 2, 3];
export const MAX_SUMMARY = 300;
export const MIN_HOURS = 1;
export const MAX_HOURS = 500;
export const MAX_CHECKLIST = 10;
export const MAX_CHECKLIST_LINE = 200;

export interface Pair {
  ar: string;
  en: string;
}
/** One checklist line being edited; `id` keeps its place in the list while others are added or removed. */
export interface ChecklistDraft extends Pair {
  id: number;
}
export interface LevelDraft {
  summary: Pair;
  hours: string;
  checklist: ChecklistDraft[];
}

export type TextErrorCode = "required" | "too_long";
export type HoursErrorCode = "required" | "out_of_range";
export type PairErrors = Partial<Record<keyof Pair, TextErrorCode>>;
export interface LevelErrors {
  summary: PairErrors;
  hours?: HoursErrorCode;
  checklist: Record<number, PairErrors>;
}

/** The `?level=` value (1 to 3), or 1 when missing or unknown. */
export function parseDepth(value: string | null): Depth {
  return DEPTH_NUMBERS.find((depth) => String(depth) === value) ?? 1;
}

/** The form's starting values from what the server holds (empty for a level not offered yet). */
export function draftOf(level: LevelEdit): LevelDraft {
  return {
    summary: { ar: level.summary?.ar ?? "", en: level.summary?.en ?? "" },
    hours: level.hours === null ? "" : String(level.hours),
    checklist: level.checklist.map((line, id) => ({ id, ar: line.ar, en: line.en })),
  };
}

function pairErrors(pair: Pair, max: number): PairErrors {
  const errors: PairErrors = {};
  for (const lang of ["ar", "en"] as const) {
    const length = pair[lang].trim().length;
    if (length === 0) errors[lang] = "required";
    else if (length > max) errors[lang] = "too_long";
  }
  return errors;
}

/** The whole number of hours, or null when the text is not one. */
export function parseHours(text: string): number | null {
  const trimmed = text.trim();
  return /^\d+$/.test(trimmed) ? Number(trimmed) : null;
}

const hasPairErrors = (errors: PairErrors): boolean =>
  errors.ar !== undefined || errors.en !== undefined;

/** What is wrong with each field of the draft. */
export function validateLevel(draft: LevelDraft): LevelErrors {
  const hours = parseHours(draft.hours);
  const errors: LevelErrors = {
    summary: pairErrors(draft.summary, MAX_SUMMARY),
    checklist: {},
  };
  if (draft.hours.trim() === "") errors.hours = "required";
  else if (hours === null || hours < MIN_HOURS || hours > MAX_HOURS) errors.hours = "out_of_range";
  for (const line of draft.checklist) {
    errors.checklist[line.id] = pairErrors(line, MAX_CHECKLIST_LINE);
  }
  return errors;
}

export function levelIsValid(draft: LevelDraft): boolean {
  const errors = validateLevel(draft);
  return (
    !hasPairErrors(errors.summary) &&
    errors.hours === undefined &&
    Object.values(errors.checklist).every((line) => !hasPairErrors(line))
  );
}

/** The request body of a valid draft: texts trimmed. Call only when `levelIsValid`. */
export function levelBody(draft: LevelDraft): LevelBody {
  return {
    summary: { ar: draft.summary.ar.trim(), en: draft.summary.en.trim() },
    hours: parseHours(draft.hours) ?? MIN_HOURS,
    checklist: draft.checklist.map((line) => ({ ar: line.ar.trim(), en: line.en.trim() })),
  };
}

/** design note: levels are a prefix, so depth d may be switched on only when depth d-1 is offered. */
export function mayOffer(levels: readonly LevelEdit[], depth: Depth): boolean {
  return depth === 1 || levels.some((level) => level.depth === depth - 1 && level.offered);
}

/** How many resources turning this level off would delete. */
export const resourcesLost = (level: LevelEdit): number => level.resources.length;
