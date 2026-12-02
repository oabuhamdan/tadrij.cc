/**
 * Shared e2e fixtures: every journey imports `test`, `expect` and `expectNoSeriousA11yViolations`
 * from here. An automatic fixture fails the test on any `console.error`, uncaught page error, or
 * request to a host other than the web origin and the media hosts; media-host requests are
 * answered locally (a 1x1 image or an empty document), so journeys never need the network.
 */
import AxeBuilder from "@axe-core/playwright";
import { test as base, expect, type Page, type Request } from "@playwright/test";
import { mediaHostNames, type MediaHosts } from "../csp.config.ts";

export { expect };

export type Language = "ar" | "en";

/** The running test's language (one test runs at a time per worker); set by the automatic fixture. */
let activeLanguage: Language = "ar";

/**
 * The address of `path` in the test's language: English is served under `/en` (ADR 0011), Arabic
 * at the unprefixed address. Keeps `path`'s search and hash.
 */
export function addressPrefix(): string {
  return activeLanguage === "en" ? "/en" : "";
}

/** `path` in the test's language; see `addressPrefix`. */
export function inLanguage(path: string): string {
  if (activeLanguage === "ar") return path;
  return path === "/" ? "/en" : `/en${path}`;
}

export interface E2eOptions {
  /** The project's language; its context starts with this language stored. */
  lang: Language;
  /**
   * Console errors this one test causes on purpose (the router error page journey), matched
   * exactly by pattern; every other console error still fails the test. Empty by default.
   */
  expectedConsoleErrors: RegExp[];
}

/** The media settings the web server's CSP was built from (exported by `make e2e`). */
export function mediaHosts(): MediaHosts {
  return {
    mediaBaseUrl: process.env.MEDIA_BASE_URL ?? "",
    mediaAllowedHosts: process.env.MEDIA_ALLOWED_HOSTS ?? "",
  };
}

const PIXEL_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=",
  "base64",
);

/** A local stand-in for a third-party response. */
function stubFor(request: Request) {
  if (request.resourceType() === "image") {
    return { status: 200, contentType: "image/png", body: PIXEL_PNG };
  }
  return { status: 200, contentType: "text/html", body: "<!doctype html><title>stub</title>" };
}

interface Fixtures {
  baselineGuard: undefined;
}

export const test = base.extend<E2eOptions & Fixtures>({
  lang: ["ar", { option: true }],
  expectedConsoleErrors: [[], { option: true }],
  baselineGuard: [
    async ({ context, page, baseURL, expectedConsoleErrors, lang }, use) => {
      activeLanguage = lang;
      const problems: string[] = [];
      const webOrigin = new URL(baseURL ?? "").origin;
      const media = new Set(mediaHostNames(mediaHosts()));
      await context.route("**/*", async (route) => {
        const url = new URL(route.request().url());
        if (url.origin === webOrigin) return route.continue();
        if (!media.has(url.hostname)) problems.push(`request to a foreign host: ${url.host}`);
        return route.fulfill(stubFor(route.request()));
      });
      page.on("console", (message) => {
        if (message.type() !== "error") return;
        const text = message.text();
        if (expectedConsoleErrors.some((pattern) => pattern.test(text))) return;
        problems.push(`console.error: ${text}`);
      });
      page.on("pageerror", (error) => {
        problems.push(`page error: ${error.message}`);
      });
      await use(undefined);
      expect(problems, "no console errors, page errors or foreign hosts").toEqual([]);
    },
    { auto: true },
  ],
});

const ANIMATION_WAIT_MS = 2000;

/**
 * Waits (at most 2 s) until no finite animation or transition is running, so axe never samples a
 * half-faded colour (the old contrast flake). Endless animations such as spinners are ignored.
 */
export async function waitForFiniteAnimations(page: Page): Promise<void> {
  await page
    .waitForFunction(
      () =>
        document
          .getAnimations()
          .every((animation) => animation.effect?.getComputedTiming().iterations === Infinity),
      undefined,
      { timeout: ANIMATION_WAIT_MS },
    )
    .catch(() => undefined);
}

/** Fails on any axe violation of serious or critical impact on the current page. */
export async function expectNoSeriousA11yViolations(page: Page): Promise<void> {
  await waitForFiniteAnimations(page);
  const results = await new AxeBuilder({ page }).analyze();
  const serious = results.violations
    .filter((violation) => violation.impact === "serious" || violation.impact === "critical")
    .map((violation) => `${violation.id}: ${violation.help} (${violation.nodes.map((node) => node.target.join(" ")).join(", ")})`);
  expect(serious, "serious or critical accessibility violations").toEqual([]);
}
