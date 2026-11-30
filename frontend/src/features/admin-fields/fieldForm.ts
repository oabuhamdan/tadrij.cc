/** The field name form as plain logic: the same limits as the server (1 to 60 characters per language, one line, no control characters). */
import type { FieldName } from "./useAdminFields";

export const NAME_MAX = 60;

export interface NameValues {
  ar: string;
  en: string;
}

export type NameProblem = "missing" | "tooLong" | "invalid";
export type NameProblems = Partial<Record<keyof NameValues, NameProblem>>;

// eslint-disable-next-line no-control-regex -- the point is to find control characters
const CONTROL = /[\u0000-\u001f\u007f]/;

const clean = (value: string): string => value.normalize("NFC").trim();

function problemOf(value: string): NameProblem | undefined {
  const text = clean(value);
  if (text === "") return "missing";
  if (text.length > NAME_MAX) return "tooLong";
  if (CONTROL.test(text)) return "invalid";
  return undefined;
}

/** The problem of each language's name; empty when the form can be sent. */
export function nameProblems(values: NameValues): NameProblems {
  const found: NameProblems = { ar: problemOf(values.ar), en: problemOf(values.en) };
  return Object.fromEntries(Object.entries(found).filter(([, problem]) => problem !== undefined));
}

/** The request body name from checked values. */
export function nameBody(values: NameValues): FieldName {
  return { ar: clean(values.ar), en: clean(values.en) };
}

/** The problem of a server `fields` map: a name that the server refuses reads as invalid. */
export function serverNameProblems(fields: Readonly<Record<string, string>>): NameProblems {
  const found: NameProblems = {};
  if ("name.ar" in fields) found.ar = "invalid";
  if ("name.en" in fields) found.en = "invalid";
  return found;
}

/** Where a row moves: the list with the row at `index` swapped with its neighbour (same list at an end). */
export function moved<T>(list: readonly T[], index: number, step: -1 | 1): T[] {
  const target = index + step;
  const next = [...list];
  if (target < 0 || target >= list.length) return next;
  const [item] = next.splice(index, 1);
  next.splice(target, 0, item as T);
  return next;
}
