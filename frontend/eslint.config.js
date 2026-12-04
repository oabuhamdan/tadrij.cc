/**
 * Lint rules (spec feature 3), each enforcing a README.md rule mechanically:
 * time only from src/clock/, HTTP only through src/api/client.ts, no dangerouslySetInnerHTML,
 * no literal JSX text (every string goes through i18n), accessible markup (jsx-a11y).
 */
import js from "@eslint/js";
import jsxA11y from "eslint-plugin-jsx-a11y";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

const clockRule = [
  "error",
  {
    selector: "NewExpression[callee.name='Date']",
    message: "Read time through src/clock/ (useNow, useToday); new Date() is only allowed there.",
  },
  {
    selector: "CallExpression[callee.object.name='Date'][callee.property.name='now']",
    message: "Read time through src/clock/ (useNow); Date.now() is only allowed there.",
  },
];

const fetchRule = [
  "error",
  { name: "fetch", message: "Call the API through src/api/client.ts (api.GET, api.POST…)." },
  { name: "XMLHttpRequest", message: "Call the API through src/api/client.ts." },
];

export default tseslint.config(
  { ignores: ["dist/", "playwright-report/", "test-results/", "src/api/schema.ts"] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  {
    files: ["**/*.{ts,tsx}"],
    plugins: { react, "react-hooks": reactHooks, "jsx-a11y": jsxA11y },
    languageOptions: { globals: { ...globals.browser } },
    settings: { react: { version: "detect" } },
    rules: {
      ...react.configs.recommended.rules,
      ...react.configs["jsx-runtime"].rules,
      ...reactHooks.configs.recommended.rules,
      ...jsxA11y.flatConfigs.strict.rules,
      "react/no-danger": "error",
      "react/jsx-no-literals": [
        "error",
        { noStrings: false, ignoreProps: true, allowedStrings: ["·", ":", "(", ")", "/", "-", "–", "—", "…", ",", "|", "•"] },
      ],
      "no-restricted-syntax": clockRule,
      "no-restricted-globals": fetchRule,
      "no-restricted-properties": [
        "error",
        { object: "window", property: "fetch", message: "Call the API through src/api/client.ts." },
      ],
    },
  },
  {
    // The app clock is the one place allowed to read the system clock (roadmap Decision).
    files: ["src/clock/**"],
    rules: { "no-restricted-syntax": "off" },
  },
  {
    // The API client is the one HTTP caller.
    files: ["src/api/client.ts"],
    rules: { "no-restricted-globals": "off" },
  },
  {
    // Node-side files: configs, e2e (Playwright runs in Node; browser code there is test code),
    // and the tooling scripts (`make audit`).
    files: ["*.config.{js,ts}", "e2e/**", "scripts/**", "**/*.test.ts"],
    languageOptions: { globals: { ...globals.node } },
    rules: { "no-restricted-globals": "off", "no-restricted-properties": "off" },
  },
  {
    files: ["public/boot.js"],
    languageOptions: { sourceType: "script", globals: { ...globals.browser } },
  },
);
