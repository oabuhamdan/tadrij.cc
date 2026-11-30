/** The create dialog's checks, the same limits as the server (titles 1 to 120, summaries 1 to 400 per language, no control characters). */
import type { NewPath } from "./useCreatePath";

export const TITLE_MAX = 120;
export const SUMMARY_MAX = 400;
export const COVER_KINDS = ["web", "js", "git", "react", "node", "sql", "python", "bi", "mobile", "deploy"] as const;

export interface CreateValues {
  titleAr: string;
  titleEn: string;
  summaryAr: string;
  summaryEn: string;
  cover: NewPath["cover_kind"];
  /** The chosen field's slug; empty until one is picked. */
  field: string;
}

export const EMPTY_CREATE: CreateValues = { titleAr: "", titleEn: "", summaryAr: "", summaryEn: "", cover: "web", field: "" };

export type CreateField = "titleAr" | "titleEn" | "summaryAr" | "summaryEn" | "field";
export type CreateProblems = Partial<Record<CreateField, "missing" | "tooLong" | "invalid">>;

// eslint-disable-next-line no-control-regex -- the point is to find control characters
const CONTROL = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/;

const clean = (value: string): string => value.normalize("NFC").trim();

function problemOf(value: string, max: number, oneLine: boolean): "missing" | "tooLong" | "invalid" | undefined {
  const text = clean(value);
  if (text === "") return "missing";
  if (text.length > max) return "tooLong";
  if (CONTROL.test(text) || (oneLine && /[\n\r]/.test(text))) return "invalid";
  return undefined;
}

/** The field problems, none when the form can be sent. */
export function createProblems(values: CreateValues): CreateProblems {
  const found: CreateProblems = {
    titleAr: problemOf(values.titleAr, TITLE_MAX, true),
    titleEn: problemOf(values.titleEn, TITLE_MAX, true),
    summaryAr: problemOf(values.summaryAr, SUMMARY_MAX, false),
    summaryEn: problemOf(values.summaryEn, SUMMARY_MAX, false),
    field: values.field === "" ? "missing" : undefined,
  };
  return Object.fromEntries(Object.entries(found).filter(([, problem]) => problem !== undefined));
}

/** The request body from checked values. */
export function createBody(values: CreateValues): NewPath {
  return {
    title: { ar: clean(values.titleAr), en: clean(values.titleEn) },
    summary: { ar: clean(values.summaryAr), en: clean(values.summaryEn) },
    cover_kind: values.cover,
    field: values.field,
  };
}
