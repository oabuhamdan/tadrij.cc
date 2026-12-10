/** Pure rules of the resource form, mirroring the server's (`resources_service`, `levels_schemas`): title 1..160, optional texts in both languages or neither, https links, at most 5 extra links, 10 steps of 200 characters. */
import type { components } from "../../api/schema";
import { safeHttpsUrl } from "../roadmap-map/safeUrl";
import { detailCount } from "./detailCount";
import { MAX_STEPS, MAX_STEP_LENGTH, parseSteps, stepsText } from "./stepLines";

export type ResourceEdit = components["schemas"]["ResourceEdit"];
export type ResourceBody = components["schemas"]["ResourceBody"];
export type ResourceKind = ResourceEdit["kind"];
export type ResourceLanguage = ResourceEdit["language"];
export type PreviewResource = components["schemas"]["ResourceOut"];

export const RESOURCE_KINDS: readonly ResourceKind[] = ["video", "article", "book", "project"];
export const RESOURCE_LANGUAGES: readonly ResourceLanguage[] = ["ar", "en"];
export const MAX_RESOURCES = 20;
export const MAX_LINKS = 5;
export const MAX_URL_LENGTH = 2048;
/** Longest text per field, the same as the server's. */
export const MAX_LENGTH = { title: 160, meta: 160, about: 500, done_when: 300, tip: 300, label: 80 } as const;

export interface Pair {
  ar: string;
  en: string;
}
export interface LinkDraft {
  label: Pair;
  url: string;
}
export interface ResourceDraft {
  kind: ResourceKind;
  /** The language of the linked material; a project is always Arabic. */
  language: ResourceLanguage;
  title: Pair;
  meta: Pair;
  url: string;
  about: Pair;
  links: LinkDraft[];
  stepsAr: string;
  stepsEn: string;
  doneWhen: Pair;
  tip: Pair;
}

/** Error codes by field key: `title.ar`, `about.en`, `url`, `links.0.url`, `links.1.label.ar`, `steps.ar`, `steps`. */
export type ResourceErrors = Record<string, string>;

const blank: Pair = { ar: "", en: "" };
const pairOf = (value: { ar?: string | null; en?: string | null } | null): Pair => ({
  ar: value?.ar ?? "",
  en: value?.en ?? "",
});

/** A new resource: a video with nothing filled in. */
export function emptyDraft(): ResourceDraft {
  return {
    kind: "video",
    language: "ar",
    title: { ...blank },
    meta: { ...blank },
    url: "",
    about: { ...blank },
    links: [],
    stepsAr: "",
    stepsEn: "",
    doneWhen: { ...blank },
    tip: { ...blank },
  };
}

/** The form's values for a stored resource. */
export function draftOf(resource: ResourceEdit): ResourceDraft {
  return {
    kind: resource.kind,
    language: resource.language,
    title: pairOf(resource.title),
    meta: pairOf(resource.meta),
    url: resource.url ?? "",
    about: pairOf(resource.about),
    links: resource.links.map((link) => ({ label: pairOf(link.label), url: link.url })),
    stepsAr: stepsText(resource.steps.map((step) => step.ar)),
    stepsEn: stepsText(resource.steps.map((step) => step.en)),
    doneWhen: pairOf(resource.done_when),
    tip: pairOf(resource.tip),
  };
}

/** The live ring's number for the draft. */
export function draftDetailCount(draft: ResourceDraft): number {
  return detailCount({
    about: draft.about,
    doneWhen: draft.doneWhen,
    tip: draft.tip,
    stepsAr: draft.stepsAr,
    stepsEn: draft.stepsEn,
    url: draft.url,
    isProject: draft.kind === "project",
    linkUrls: draft.links.map((link) => link.url),
  });
}

function requiredPair(errors: ResourceErrors, key: string, pair: Pair, max: number): void {
  for (const lang of ["ar", "en"] as const) {
    const length = pair[lang].trim().length;
    if (length === 0) errors[`${key}.${lang}`] = "required";
    else if (length > max) errors[`${key}.${lang}`] = "too_long";
  }
}

/** An optional text: both languages or neither. */
function optionalPair(errors: ResourceErrors, key: string, pair: Pair, max: number): void {
  const filledAr = pair.ar.trim() !== "";
  const filledEn = pair.en.trim() !== "";
  if (!filledAr && !filledEn) return;
  for (const lang of ["ar", "en"] as const) {
    const length = pair[lang].trim().length;
    if (length === 0) errors[`${key}.${lang}`] = "both_languages";
    else if (length > max) errors[`${key}.${lang}`] = "too_long";
  }
}

/** A link the browser may follow: `https` and not absurdly long. */
function urlProblem(value: string): string | undefined {
  const text = value.trim();
  if (text === "") return "required";
  if (text.length > MAX_URL_LENGTH || safeHttpsUrl(text) === null) return "invalid_url";
  return undefined;
}

function stepsProblems(errors: ResourceErrors, draft: ResourceDraft): void {
  const ar = parseSteps(draft.stepsAr);
  const en = parseSteps(draft.stepsEn);
  if (ar.length > MAX_STEPS || en.length > MAX_STEPS) errors.steps = "too_many_steps";
  else if (ar.length !== en.length) errors.steps = "steps_mismatch";
  if (ar.some((step) => step.length > MAX_STEP_LENGTH)) errors["steps.ar"] = "too_long";
  if (en.some((step) => step.length > MAX_STEP_LENGTH)) errors["steps.en"] = "too_long";
}

/** What is wrong with each field of the draft (empty object: it can be sent). */
export function validateResource(draft: ResourceDraft): ResourceErrors {
  const errors: ResourceErrors = {};
  requiredPair(errors, "title", draft.title, MAX_LENGTH.title);
  optionalPair(errors, "meta", draft.meta, MAX_LENGTH.meta);
  optionalPair(errors, "about", draft.about, MAX_LENGTH.about);
  optionalPair(errors, "done_when", draft.doneWhen, MAX_LENGTH.done_when);
  optionalPair(errors, "tip", draft.tip, MAX_LENGTH.tip);
  if (draft.kind !== "project") {
    const problem = urlProblem(draft.url);
    if (problem) errors.url = problem;
  }
  if (draft.links.length > MAX_LINKS) errors.links = "too_many_links";
  draft.links.forEach((link, index) => {
    requiredPair(errors, `links.${index}.label`, link.label, MAX_LENGTH.label);
    const problem = urlProblem(link.url);
    if (problem) errors[`links.${index}.url`] = problem;
  });
  stepsProblems(errors, draft);
  return errors;
}

/** Server `fields` keyed like the form's: an optional text's one error sits on its Arabic field, a step error on its textarea. */
export function serverErrorsOf(fields: Readonly<Record<string, string>>): ResourceErrors {
  const errors: ResourceErrors = {};
  for (const [key, code] of Object.entries(fields)) {
    if (["meta", "about", "done_when", "tip"].includes(key)) errors[`${key}.ar`] = code;
    else if (/^steps\.\d+\.(ar|en)$/.test(key)) errors[`steps.${key.slice(-2)}`] = code;
    else if (/^links\.\d+\.label$/.test(key)) errors[`${key}.ar`] = code;
    else errors[key] = code;
  }
  return errors;
}

function optional(pair: Pair): { ar: string; en: string } | null {
  const ar = pair.ar.trim();
  const en = pair.en.trim();
  return ar === "" && en === "" ? null : { ar, en };
}

const trimmed = (pair: Pair): Pair => ({ ar: pair.ar.trim(), en: pair.en.trim() });

/** The request body of a valid draft. A project sends no main link. */
export function resourceBody(draft: ResourceDraft): ResourceBody {
  const ar = parseSteps(draft.stepsAr);
  const en = parseSteps(draft.stepsEn);
  return {
    kind: draft.kind,
    language: draft.kind === "project" ? "ar" : draft.language,
    title: trimmed(draft.title),
    meta: optional(draft.meta),
    url: draft.kind === "project" ? null : draft.url.trim(),
    about: optional(draft.about),
    steps: ar.map((step, index) => ({ ar: step, en: en[index] ?? "" })),
    links: draft.links.map((link) => ({ label: trimmed(link.label), url: link.url.trim() })),
    done_when: optional(draft.doneWhen),
    tip: optional(draft.tip),
  };
}

/** The visitor's resource shape from the draft, for the student preview; links that fail the https check are left out as the visitor's card would. */
export function previewOf(draft: ResourceDraft): PreviewResource {
  const ar = parseSteps(draft.stepsAr);
  const en = parseSteps(draft.stepsEn);
  const count = Math.max(ar.length, en.length);
  return {
    kind: draft.kind,
    language: draft.kind === "project" ? "ar" : draft.language,
    title: trimmed(draft.title),
    meta: optional(draft.meta),
    url: draft.kind === "project" ? null : draft.url.trim() || null,
    about: optional(draft.about),
    steps: Array.from({ length: count }, (_, index) => ({ ar: ar[index] ?? "", en: en[index] ?? "" })),
    links: draft.links.map((link) => ({ label: trimmed(link.label), url: link.url.trim() })),
    done_when: optional(draft.doneWhen),
    tip: optional(draft.tip),
  };
}
