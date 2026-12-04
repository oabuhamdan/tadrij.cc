/**
 * Journeys of `public-html` (ADR 0011): the language is the address prefix (English under /en,
 * Arabic unprefixed), the language button loads the twin address, the head follows client-side
 * navigation, and the brand comes from `GET /api/site`. Each runs in both language projects.
 */
import type { Page, Route } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const OTHER: Record<Language, Language> = { ar: "en", en: "ar" };
const DIR: Record<Language, string> = { ar: "rtl", en: "ltr" };
/** The address prefix of each language. */
const PREFIX: Record<Language, string> = { ar: "", en: "/en" };
const ROADMAPS: Record<Language, string> = { ar: "المسارات", en: "Roadmaps" };
const SIGN_IN: Record<Language, string> = { ar: "تسجيل الدخول", en: "Sign in" };
const SWITCH: Record<Language, string> = { ar: "English", en: "العربية" };
const HOME: Record<Language, string> = { ar: "مسار، الصفحة الرئيسية", en: "Tadrij home" };

function banner(page: Page) {
  return page.getByRole("banner");
}

async function expectLanguage(page: Page, lang: Language) {
  await expect(page.locator("html")).toHaveAttribute("lang", lang);
  await expect(page.locator("html")).toHaveAttribute("dir", DIR[lang]);
}

test("a stored English visitor on an Arabic address lands on its /en twin, search and hash kept", async ({ page, lang }) => {
  await page.goto("/roadmaps?q=1#top");
  await expect(page).toHaveURL(`${PREFIX[lang]}/roadmaps?q=1#top`);
  await expectLanguage(page, lang);
});

test("the address wins over the stored language", async ({ page, lang }) => {
  test.skip(lang === "en", "a stored English visitor is redirected to /en by design (the test above)");
  await page.goto("/en/roadmaps");
  await expect(page).toHaveURL("/en/roadmaps");
  await expectLanguage(page, "en");
});

test("the language button loads the twin address and keeps search and hash", async ({ page, lang }) => {
  const other = OTHER[lang];
  await page.goto(`${PREFIX[lang]}/roadmaps?q=1#top`);
  await banner(page).getByRole("button", { name: SWITCH[lang] === "English" ? "Switch language to English" : "التبديل إلى العربية" }).click();
  await expect(page).toHaveURL(`${PREFIX[other]}/roadmaps?q=1#top`);
  await expectLanguage(page, other);
  // The choice is remembered: the other language's unprefixed visit lands where it was left.
  await page.goto("/roadmaps");
  await expect(page).toHaveURL(`${PREFIX[other]}/roadmaps`);
});

test("every link keeps working under the prefix: browse, sign in and a panel guard", async ({ page, lang }) => {
  const base = PREFIX[lang];
  await page.goto(`${base}/`);
  await banner(page).getByRole("link", { name: ROADMAPS[lang], exact: true }).click();
  await expect(page).toHaveURL(`${base}/roadmaps`);
  await expectLanguage(page, lang);
  await page.locator("main a[href*='/roadmaps/']").first().click();
  await expect(page).toHaveURL(new RegExp(`${base}/roadmaps/[a-z0-9-]+$`));
  await banner(page).getByRole("link", { name: SIGN_IN[lang], exact: true }).click();
  await expect(page).toHaveURL(`${base}/sign-in`);
  await page.goto(`${base}/dashboard`);
  // The guard asks for a sign-in in place; its link keeps the prefix and a prefix-free `next`.
  await expect(page.getByRole("main").getByRole("link", { name: SIGN_IN[lang], exact: true })).toHaveAttribute(
    "href",
    `${base}/sign-in?next=%2Fdashboard`,
  );
  await expectLanguage(page, lang);
});

test("the head follows client-side navigation without duplicates and hides private pages", async ({ page, lang }) => {
  const base = PREFIX[lang];
  const canonical = page.locator("link[rel=canonical]");
  const robots = page.locator('meta[name="robots"]');
  await page.goto(`${base}/`);
  await banner(page).getByRole("link", { name: ROADMAPS[lang], exact: true }).click();
  await expect(page).toHaveURL(`${base}/roadmaps`);
  await expect(canonical).toHaveCount(1);
  await expect(canonical).toHaveAttribute("href", new RegExp(`${base}/roadmaps$`));
  await expect(page.locator("link[rel=alternate][hreflang]")).toHaveCount(3);
  await expect(page.locator('link[hreflang="ar"]')).toHaveAttribute("href", /\/roadmaps$/);
  await expect(page.locator('link[hreflang="en"]')).toHaveAttribute("href", /\/en\/roadmaps$/);
  await expect(robots).toHaveCount(0);

  await banner(page).getByRole("link", { name: SIGN_IN[lang], exact: true }).click();
  await expect(page).toHaveURL(`${base}/sign-in`);
  await expect(robots).toHaveAttribute("content", "noindex");
  await expect(canonical).toHaveCount(0);

  await banner(page).getByRole("link", { name: HOME[lang] }).click();
  await banner(page).getByRole("link", { name: ROADMAPS[lang], exact: true }).click();
  await expect(canonical).toHaveCount(1);
  await expect(robots).toHaveCount(0);
});

/** Answers `GET /api/site` with the real body, its brand name replaced. */
async function renameBrand(route: Route) {
  const response = await route.fetch();
  const body = (await response.json()) as { brand: { name: { ar: string; en: string } } };
  body.brand.name = { ar: "أطلس", en: "Atlas" };
  await route.fulfill({ response, json: body });
}

test("the brand shown comes from the API", async ({ page, lang }) => {
  const name = lang === "ar" ? "أطلس" : "Atlas";
  await page.route("**/api/site", renameBrand);
  await page.goto(`${PREFIX[lang]}/roadmaps`);
  await expect(banner(page).getByRole("link", { name: new RegExp(name) })).toBeVisible();
  await expect(page.getByRole("contentinfo")).toContainText(`© 2026 ${name}`);
  await expect(page).toHaveTitle(new RegExp(`· ${name}$`));
  await expectNoSeriousA11yViolations(page);
});

test.describe("when the site call fails", () => {
  test.use({ expectedConsoleErrors: [/Failed to load resource/] });

  test("the page still works and shows the neutral fallback for the brand", async ({ page, lang }) => {
    await page.route("**/api/site", (route) => route.fulfill({ status: 500, json: { code: "internal", message: "x", fields: {} } }));
    await page.goto(`${PREFIX[lang]}/roadmaps`);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(banner(page).getByRole("link", { name: new RegExp("…") })).toBeVisible();
    await expect(page.getByRole("contentinfo")).toContainText("©");
  });
});
