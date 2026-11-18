/**
 * String resources: one namespace per folder, discovered from `strings.{en,ar}.json` files
 * (`src/app/`, `src/design-system/` and each `src/features/<feature>/`), so a feature never edits a central list.
 * `stringsProblems` is the rule the parity test enforces: both languages carry the same keys,
 * no value is empty, and plural keys are complete for each language.
 */
import { LANGUAGES, type Language } from "./language";

export interface StringTree {
  [key: string]: string | StringTree;
}
export type Resources = Record<Language, Record<string, StringTree>>;

/** Plural suffixes i18next asks for, per language (`Intl.PluralRules`): Arabic has six forms. */
export const PLURAL_SUFFIXES: Record<Language, readonly string[]> = {
  ar: ["zero", "one", "two", "few", "many", "other"],
  en: ["one", "other"],
};
const ANY_PLURAL = /_(zero|one|two|few|many|other)$/;

/** Groups files like `../features/roadmaps/strings.en.json` into `{en: {roadmaps: …}}`. */
export function buildResources(files: Record<string, StringTree>): Resources {
  const resources: Resources = { ar: {}, en: {} };
  for (const [path, tree] of Object.entries(files)) {
    const match = /([^/]+)\/strings\.([a-z]+)\.json$/.exec(path);
    const namespace = match?.[1];
    const lang = match?.[2];
    if (namespace === undefined || !LANGUAGES.some((known) => known === lang)) {
      throw new Error(`Unexpected strings file: ${path}`);
    }
    resources[lang as Language][namespace] = tree;
  }
  return resources;
}

/** Every leaf as a dotted key with its value. */
function flatten(tree: StringTree, prefix = ""): Map<string, string> {
  const leaves = new Map<string, string>();
  for (const [key, value] of Object.entries(tree)) {
    const path = prefix ? `${prefix}.${key}` : key;
    if (typeof value === "string") {
      leaves.set(path, value);
      continue;
    }
    for (const [childPath, childValue] of flatten(value, path)) leaves.set(childPath, childValue);
  }
  return leaves;
}

/** Problems in one language's namespace on its own: empty values, incomplete plural sets. */
function ownProblems(lang: Language, namespace: string, leaves: Map<string, string>): string[] {
  const problems: string[] = [];
  const pluralBases = new Set<string>();
  for (const [key, value] of leaves) {
    if (value.trim() === "") problems.push(`${lang}:${namespace}:${key} is empty`);
    if (ANY_PLURAL.test(key)) pluralBases.add(key.replace(ANY_PLURAL, ""));
  }
  for (const base of pluralBases) {
    for (const suffix of PLURAL_SUFFIXES[lang]) {
      if (!leaves.has(`${base}_${suffix}`)) {
        problems.push(`${lang}:${namespace}:${base}_${suffix} is missing (plural)`);
      }
    }
  }
  return problems;
}

/** Keys with plural suffixes folded together, so `ar` and `en` plural sets compare equal. */
function baseKeys(leaves: Map<string, string>): Set<string> {
  return new Set([...leaves.keys()].map((key) => key.replace(ANY_PLURAL, "")));
}

/** Every reason the resources are incomplete; empty when Arabic and English are in step. */
export function stringsProblems(resources: Resources): string[] {
  const namespaces = new Set([...Object.keys(resources.ar), ...Object.keys(resources.en)]);
  const problems: string[] = [];
  for (const namespace of [...namespaces].sort()) {
    const leaves = {
      ar: flatten(resources.ar[namespace] ?? {}),
      en: flatten(resources.en[namespace] ?? {}),
    };
    for (const lang of LANGUAGES) problems.push(...ownProblems(lang, namespace, leaves[lang]));
    const keys = { ar: baseKeys(leaves.ar), en: baseKeys(leaves.en) };
    for (const lang of LANGUAGES) {
      const other = lang === "ar" ? "en" : "ar";
      for (const key of keys[lang]) {
        if (!keys[other].has(key)) problems.push(`${other}:${namespace}:${key} is missing`);
      }
    }
  }
  return problems;
}

/**
 * The app's own string files, found at build time (no central list). The design preview's
 * strings join only when its build flag is on, so production bundles leave them out, as they
 * leave out its routes (`src/features/design-preview/routes.tsx`).
 */
export function discoveredStringFiles(): Record<string, StringTree> {
  const files = import.meta.glob<StringTree>(
    [
      "../app/strings.{en,ar}.json",
      "../design-system/strings.{en,ar}.json",
      "../features/*/strings.{en,ar}.json",
      "!../features/design-preview/strings.{en,ar}.json",
    ],
    { eager: true, import: "default" },
  );
  if (import.meta.env.VITE_DESIGN_PREVIEW !== "1") return files;
  const preview = import.meta.glob<StringTree>("../features/design-preview/strings.{en,ar}.json", {
    eager: true,
    import: "default",
  });
  return { ...files, ...preview };
}
