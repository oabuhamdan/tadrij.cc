/** Journeys of the web-app skeleton (spec feature 3), in Arabic and English. */
import { buildCsp } from "../csp.config.ts";
import { expect, expectNoSeriousA11yViolations, mediaHosts, test, type Language } from "./fixtures";

const BRAND: Record<Language, string> = { ar: "مسار", en: "Masar" };
const DIR: Record<Language, string> = { ar: "rtl", en: "ltr" };
const NOT_FOUND: Record<Language, string> = { ar: "الصفحة غير موجودة", en: "Page not found" };
const HOME_LINK: Record<Language, string> = { ar: "العودة إلى الرئيسية", en: "Back to home" };
const OTHER: Record<Language, Language> = { ar: "en", en: "ar" };

/** Presses Tab until `target` has focus (at most 20 times), as a keyboard user would. */
async function tabTo(page: import("@playwright/test").Page, target: import("@playwright/test").Locator) {
  for (let step = 0; step < 20; step += 1) {
    await page.keyboard.press("Tab");
    if (await target.evaluate((element) => element === document.activeElement)) return;
  }
  throw new Error("Tab never reached the element");
}

async function expectLanguage(page: import("@playwright/test").Page, lang: Language) {
  await expect(page.locator("html")).toHaveAttribute("lang", lang);
  await expect(page.locator("html")).toHaveAttribute("dir", DIR[lang]);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(BRAND[lang]);
}

test.describe("first visit", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("opens in Arabic, right to left", async ({ page }) => {
    await page.goto("/");
    await expectLanguage(page, "ar");
  });
});

test("home shows the brand and the app clock's time in Amman", async ({ page, lang }) => {
  await page.goto("/");
  await expectLanguage(page, lang);
  const now = page.getByTestId("home-now");
  await expect(now).toContainText("17:00");
  await expect(now).toContainText("Asia/Amman");
  await expect(now).toContainText(lang === "ar" ? "20 أكتوبر" : "October 20");
  await expectNoSeriousA11yViolations(page);
});

test("the language switch works from the keyboard and survives a reload", async ({ page, lang }) => {
  await page.goto("/");
  const other = OTHER[lang];
  await expectLanguage(page, lang);
  const button = page.getByRole("banner").getByRole("button", { name: lang === "ar" ? "English" : "العربية" });
  await tabTo(page, button);
  await expect(button).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");
  await expectLanguage(page, other);
  await page.reload();
  await expectLanguage(page, other);
  await expect(page).toHaveTitle(BRAND[other]);
});

test("an unknown URL shows the localized not-found page with a working link home", async ({ page, lang }) => {
  await page.goto("/no-such-page");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(NOT_FOUND[lang]);
  await expectNoSeriousA11yViolations(page);
  const link = page.getByRole("main").getByRole("link", { name: HOME_LINK[lang] });
  await tabTo(page, link);
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL("/");
  await expectLanguage(page, lang);
});

test("the document is served with the CSP built from the media settings", async ({ page }) => {
  for (const path of ["/", "/no-such-page"]) {
    const response = await page.goto(path);
    const headers = response?.headers() ?? {};
    expect(headers["content-security-policy"]).toBe(buildCsp(mediaHosts()));
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["referrer-policy"]).toBe("strict-origin-when-cross-origin");
  }
});

test("the loading skeleton shows at once and its text after two seconds, until the clock answers", async ({ page, lang }) => {
  let release: () => void = () => undefined;
  const answered = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/time", async (route) => {
    await answered;
    await route.continue();
  });
  await page.goto("/");
  await expect(page.locator("[aria-busy='true']")).toBeVisible();
  const status = page.getByRole("status");
  await expect(status).toHaveText("");
  await expect(status).toHaveText(lang === "ar" ? "جارٍ التحميل…" : "Loading…", { timeout: 4000 });
  release();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(BRAND[lang]);
});

test.describe("reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  test("turns transitions off", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("banner").getByRole("button")).toHaveCSS("transition-duration", "1e-05s");
  });
});

test("the API's CSRF cookie reaches the browser on the e2e origin", async ({ page, context }) => {
  await page.goto("/");
  const ok = await page.evaluate(async () => (await window.fetch("/api/csrf")).ok);
  expect(ok).toBe(true);
  const cookies = await context.cookies();
  expect(cookies.map((cookie) => cookie.name)).toContain("masar_csrf");
  expect(await page.evaluate(() => document.cookie)).toContain("masar_csrf=");
});
