/**
 * The brand name lives in the API's settings only (`BRAND_NAME_*`). This guard fails when a
 * string or source file spells it out, so a rename needs one settings change and nothing else.
 * Arabic "مسار" is also the everyday word for "path", so Arabic is checked by the phrases that
 * name the brand; the English literal is checked everywhere in `src/`.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const SRC = join(import.meta.dirname, "..", "..");

/** Files that may spell the brand: the generated API types (a docstring quotes a default). */
const ALLOWED = new Set(["api/schema.ts"]);

const ENGLISH_BRAND = /Tadrij/;
/** Arabic phrases in which "مسار" is the brand, not the word "path". */
const ARABIC_BRAND_PHRASES = [
  /"مسار"/, // a value that is the name alone
  /[·:] مسار"/, // "<title> · تدريج"
  /© \{\{year\}\} مسار/,
  /"مسار[،:]/, // "مسار، الصفحة الرئيسية", "مسار: تعلّم ..."
  /"مسار بالأرقام"/,
  /فريق مسار/,
  /على مسار["؟]/, // "who is on <brand>", "teach on <brand>?"
  /(?:للتدريس|مدرّباً) في مسار"/, // "invited to teach on <brand>"
];

function sourceFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return sourceFiles(path);
    return /\.(ts|tsx|css|json|md)$/.test(entry.name) ? [path] : [];
  });
}

describe("the brand literal", () => {
  const offenders = sourceFiles(SRC)
    .filter((file) => !ALLOWED.has(relative(SRC, file)))
    .filter((file) => !file.endsWith("brandLiteral.test.ts"))
    .flatMap((file) => {
      const text = readFileSync(file, "utf8");
      const isStrings = file.endsWith(".json");
      const phrases = isStrings ? ARABIC_BRAND_PHRASES : [];
      const found = ENGLISH_BRAND.test(text) || phrases.some((phrase) => phrase.test(text));
      return found ? [relative(SRC, file)] : [];
    });

  it("appears in no string or source file; the brand comes from GET /api/site", () => {
    expect(offenders).toEqual([]);
  });
});
