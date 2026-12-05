/**
 * E2E on the installed Chrome (`make e2e SLOT=<n>`): the API on API_PORT (test env, frozen
 * clock, database tadrij_e2e_<n>) and the production build through `vite preview` on WEB_PORT,
 * so journeys run under the real CSP. The Makefile sets every variable; run it through make.
 */
import { defineConfig } from "@playwright/test";
import type { E2eOptions } from "./e2e/fixtures.ts";

function required(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is not set: run the suite with \`make e2e SLOT=<n>\``);
  return value;
}

const apiPort = required("API_PORT");
const webPort = required("WEB_PORT");
const webOrigin = `http://127.0.0.1:${webPort}`;

/** A context whose stored language is `lang`, as if the visitor had chosen it before. */
function storedLanguage(lang: "ar" | "en") {
  return {
    cookies: [],
    origins: [{ origin: webOrigin, localStorage: [{ name: "tadrij.lang", value: lang }] }],
  };
}

const SECTIONS_SPEC = /(site-sections|ai-paths)\.spec\.ts$/;

export default defineConfig<E2eOptions>({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: webOrigin,
    channel: "chrome",
    timezoneId: "Asia/Amman",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "ar", testIgnore: SECTIONS_SPEC, use: { lang: "ar", locale: "ar", storageState: storedLanguage("ar") } },
    { name: "en", testIgnore: SECTIONS_SPEC, use: { lang: "en", locale: "en", storageState: storedLanguage("en") } },
    // Changes shared site switches (public sections, AI path creation) for a while, so it runs after every other spec, English then Arabic.
    {
      name: "sections-en",
      testMatch: SECTIONS_SPEC,
      dependencies: ["ar", "en"],
      use: { lang: "en", locale: "en", storageState: storedLanguage("en") },
    },
    {
      name: "sections-ar",
      testMatch: SECTIONS_SPEC,
      dependencies: ["sections-en"],
      use: { lang: "ar", locale: "ar", storageState: storedLanguage("ar") },
    },
  ],
  webServer: [
    {
      command: `../backend/.venv/bin/uvicorn app.main:app --app-dir ../backend --host 127.0.0.1 --port ${apiPort} --no-access-log`,
      url: `http://127.0.0.1:${apiPort}/api/health`,
      reuseExistingServer: false,
      stdout: "ignore",
      stderr: "pipe",
      timeout: 60_000,
    },
    {
      command: `node_modules/.bin/vite preview --port ${webPort} --strictPort`,
      url: webOrigin,
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
});
