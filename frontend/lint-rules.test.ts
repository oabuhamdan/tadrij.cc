/** Proves each project lint rule fires on a deliberately bad sample (spec feature 3). */
import { ESLint } from "eslint";
import stylelint from "stylelint";
import { describe, expect, it } from "vitest";

const eslint = new ESLint({ cwd: import.meta.dirname });

async function eslintRules(code: string, filePath: string): Promise<string[]> {
  const [result] = await eslint.lintText(code, { filePath });
  return (result?.messages ?? []).map((message) => message.ruleId ?? message.message);
}

async function stylelintRules(code: string, codeFilename: string): Promise<string[]> {
  const { results } = await stylelint.lint({ code, codeFilename, cwd: import.meta.dirname });
  return (results[0]?.warnings ?? []).map((warning) => warning.rule);
}

const FEATURE_FILE = "src/features/sample/Sample.tsx";

describe("ESLint", () => {
  it("forbids reading the system clock outside src/clock/", async () => {
    const code = "export const a = Date.now();\nexport const b = new Date();\n";
    expect(await eslintRules(code, FEATURE_FILE)).toEqual(["no-restricted-syntax", "no-restricted-syntax"]);
    expect(await eslintRules(code, "src/clock/sample.ts")).toEqual([]);
  });

  it("forbids fetch outside src/api/client.ts", async () => {
    const code = "export const load = () => fetch('/api/time');\n";
    expect(await eslintRules(code, FEATURE_FILE)).toEqual(["no-restricted-globals"]);
    expect(await eslintRules(code, "src/api/client.ts")).toEqual([]);
  });

  it("forbids dangerouslySetInnerHTML", async () => {
    const code = "export const A = ({ h }: { h: string }) => <div dangerouslySetInnerHTML={{ __html: h }} />;\n";
    expect(await eslintRules(code, FEATURE_FILE)).toContain("react/no-danger");
  });

  it("forbids literal JSX text but allows punctuation", async () => {
    expect(await eslintRules("export const A = () => <p>Hello</p>;\n", FEATURE_FILE)).toEqual([
      "react/jsx-no-literals",
    ]);
    expect(await eslintRules("export const A = () => <p>·</p>;\n", FEATURE_FILE)).toEqual([]);
  });

  it("forbids `any`", async () => {
    expect(await eslintRules("export const a: any = 1;\n", FEATURE_FILE)).toEqual([
      "@typescript-eslint/no-explicit-any",
    ]);
  });
});

describe("Stylelint", () => {
  it("forbids hex colours outside tokens.css", async () => {
    const code = ".a {\n  color: #0e6b6b;\n}\n";
    expect(await stylelintRules(code, "src/features/sample/Sample.module.css")).toEqual(["color-no-hex"]);
    expect(await stylelintRules(":root {\n  --x: #0e6b6b;\n}\n", "src/design-system/tokens.css")).toEqual([]);
  });

  it("forbids physical properties and values", async () => {
    const code = ".a {\n  margin-left: 4px;\n  padding-right: 4px;\n  left: 0;\n  text-align: left;\n}\n";
    const rules = await stylelintRules(code, "src/features/sample/Sample.module.css");
    expect(rules.filter((rule) => rule === "logical-css/require-logical-properties")).toHaveLength(3);
    expect(rules).toContain("logical-css/require-logical-keywords");
  });
});
