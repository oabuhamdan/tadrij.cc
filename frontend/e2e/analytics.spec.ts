/**
 * Journeys of the analytics consent (feature analytics, ADR 0013) in Arabic and English. `/api/site`
 * is answered with a measurement ID for these tests, the page's CSP gets Google's script host the way
 * production's does when an ID is set, and every Google request is answered locally and recorded:
 * nothing ever reaches Google.
 */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const MEASUREMENT_ID = "G-TESTID1234";
const CONSENT_KEY = "tadrij.analytics-consent";

const FLOW = {
  ar: { name: "الاسم", email: "البريد الإلكتروني", password: "كلمة المرور", signUp: "أنشئ حسابي", data: "تحليل البيانات", beginner: "مبتدئ", mastery: "الإتقان", next: "التالي", start: "ابدأ المسار", share: "مشاركة", copy: "نسخ الرابط" },
  en: { name: "Name", email: "Email", password: "Password", signUp: "Create my account", data: "Data Analysis", beginner: "Beginner", mastery: "Mastery", next: "Next", start: "Start path", share: "Share", copy: "Copy link" },
} as const;

const COPY = {
  ar: { region: "ملفات تعريف الارتباط والتحليلات", accept: "قبول التحليلات", decline: "رفض", settings: "إعدادات ملفات تعريف الارتباط", privacy: "اقرأ صفحة الخصوصية" },
  en: { region: "Cookies and analytics", accept: "Accept analytics", decline: "Decline", settings: "Cookie settings", privacy: "Read the Privacy page" },
} as const;

/** Serves `/api/site` with the measurement ID, widens the CSP like the server does, and records Google requests. */
async function enableAnalytics(page: Page): Promise<string[]> {
  const googleRequests: string[] = [];
  await page.route(/(googletagmanager|google-analytics)\.com/, async (route) => {
    googleRequests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "application/javascript", body: "" });
  });
  await page.route("**/api/site", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as Record<string, unknown>;
    await route.fulfill({ response, json: { ...body, ga_measurement_id: MEASUREMENT_ID } });
  });
  await page.route("**/*", async (route) => {
    if (route.request().resourceType() !== "document") return route.fallback();
    const response = await route.fetch();
    const csp = (response.headers()["content-security-policy"] ?? "").replace("script-src 'self'", "script-src 'self' https://www.googletagmanager.com");
    return route.fulfill({ response, headers: { ...response.headers(), "content-security-policy": csp } });
  });
  return googleRequests;
}

/** The commands the page pushed to `dataLayer`, each as its list of arguments. */
async function dataLayer(page: Page): Promise<unknown[][]> {
  return page.evaluate(() => (window.dataLayer ?? []).map((entry) => Array.from(entry as ArrayLike<unknown>)));
}

async function storedChoice(page: Page): Promise<string | null> {
  return page.evaluate((key) => localStorage.getItem(key), CONSENT_KEY);
}

test("nothing loads and no banner shows while the API has no measurement ID", async ({ page }) => {
  const googleRequests: string[] = [];
  await page.route(/(googletagmanager|google-analytics)\.com/, async (route) => {
    googleRequests.push(route.request().url());
    await route.abort();
  });
  await page.goto("/roadmaps");
  await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
  await expect(page.getByRole("region", { name: /Cookies|ملفات/ })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /Cookie settings|إعدادات ملفات/ })).toHaveCount(0);
  expect(await page.evaluate(() => window.gtag === undefined)).toBe(true);
  expect(googleRequests).toEqual([]);
});

test("consent is denied and Google is not requested before a choice; Accept loads the tag once and counts page views", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  const googleRequests = await enableAnalytics(page);
  await page.goto("/roadmaps?utm_source=post&utm_medium=social&q=private");
  const banner = page.getByRole("region", { name: copy.region });
  await expect(banner).toBeVisible();
  await expect(banner.getByRole("link", { name: copy.privacy })).toHaveAttribute("href", /\/privacy$/);
  expect(googleRequests).toEqual([]);
  const before = await dataLayer(page);
  expect(before[0]).toEqual(["consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "denied" }]);
  expect(before.some((command) => command[0] === "event")).toBe(false);
  await expectNoSeriousA11yViolations(page);

  await banner.getByRole("button", { name: copy.accept }).focus();
  await page.keyboard.press("Enter");
  await expect(banner).toHaveCount(0);
  expect(await storedChoice(page)).toBe("granted");
  await expect.poll(() => googleRequests.length).toBe(1);
  expect(googleRequests[0]).toBe(`https://www.googletagmanager.com/gtag/js?id=${MEASUREMENT_ID}`);
  const prefix = lang === "en" ? "/en" : "";
  await expect
    .poll(async () => (await dataLayer(page)).filter((command) => command[0] === "event" && command[1] === "page_view"))
    .toEqual([["event", "page_view", { page_path: `${prefix}/roadmaps?utm_source=post&utm_medium=social`, page_location: expect.stringContaining(`${prefix}/roadmaps?utm_source=post&utm_medium=social`) }]]);

  await page.getByRole("link", { name: /web|الويب/i }).first().click();
  await expect.poll(async () => (await dataLayer(page)).filter((command) => command[1] === "page_view").length).toBe(2);
  expect(JSON.stringify(await dataLayer(page))).not.toContain("private");

  expect(googleRequests).toHaveLength(1);
  await page.goto("/sign-in");
  await expect(page.getByRole("tab").first()).toBeVisible();
  expect((await dataLayer(page)).filter((command) => command[1] === "page_view")).toHaveLength(0);
  // The reload above is a new document: a remembered Accept loads the tag again, once.
  expect(googleRequests).toHaveLength(2);
});

test("Decline never loads the tag, survives a reload and reopens from the footer", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  const googleRequests = await enableAnalytics(page);
  await page.goto("/roadmaps");
  const banner = page.getByRole("region", { name: copy.region });
  await banner.getByRole("button", { name: copy.decline }).click();
  await expect(banner).toHaveCount(0);
  expect(await storedChoice(page)).toBe("denied");

  await page.reload();
  await expect(page.getByRole("button", { name: copy.settings })).toBeVisible();
  await expect(banner).toHaveCount(0);
  expect(googleRequests).toEqual([]);
  expect((await dataLayer(page)).some((command) => command[0] === "event")).toBe(false);

  await page.getByRole("button", { name: copy.settings }).click();
  await expect(banner).toBeVisible();
  await expect(banner).toBeFocused();
  await banner.getByRole("button", { name: copy.accept }).click();
  await expect.poll(() => googleRequests.length).toBe(1);
  expect(await storedChoice(page)).toBe("granted");
});

test("the banner stays in the flow on a phone and does not cover the page", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await enableAnalytics(page);
  await page.setViewportSize({ width: 375, height: 667 });
  await page.goto("/roadmaps");
  const banner = page.getByRole("region", { name: copy.region });
  await expect(banner).toBeVisible();
  const bannerBox = await banner.boundingBox();
  const mainBox = await page.locator("main#main").boundingBox();
  if (bannerBox === null || mainBox === null) throw new Error("missing box");
  expect(bannerBox.y + bannerBox.height).toBeLessThanOrEqual(mainBox.y + 1);
  expect(await banner.evaluate((element) => getComputedStyle(element).position)).toBe("static");
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  await expectNoSeriousA11yViolations(page);
});

/** The key events in `dataLayer`, as [name, params]. */
async function keyEvents(page: Page): Promise<unknown[][]> {
  return (await dataLayer(page)).filter((c) => c[0] === "event" && c[1] !== "page_view").map((c) => [c[1], c[2]]);
}

test("sign_up, start_path and share reach the tag, even after a full page load, with no personal data", async ({ page, context, lang }: { page: Page; context: import("@playwright/test").BrowserContext; lang: Language }) => {
  const copy = COPY[lang];
  const flow = FLOW[lang];
  const email = `learner-${randomUUID()}@mail.example`;
  const googleRequests = await enableAnalytics(page);
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/sign-up");
  await page.getByRole("region", { name: copy.region }).getByRole("button", { name: copy.accept }).click();
  await expect.poll(() => googleRequests.length).toBe(1);
  await page.getByLabel(flow.name).fill("Nour");
  await page.getByLabel(flow.email).fill(email);
  await page.getByLabel(flow.password).fill(`pw-${randomUUID()}`);
  await page.getByRole("button", { name: flow.signUp }).click();
  await expect(page).toHaveURL(/\/onboarding/);
  await expect.poll(() => keyEvents(page)).toEqual([["sign_up", {}]]);

  await page.reload();
  await page.getByRole("radio", { name: new RegExp(flow.data) }).click();
  await page.getByRole("button", { name: flow.next }).click();
  await page.getByRole("radio", { name: new RegExp(flow.beginner) }).click();
  await page.getByRole("button", { name: flow.next }).click();
  await page.getByRole("radio", { name: new RegExp(flow.mastery) }).click();
  await page.getByRole("button", { name: flow.next }).click();
  await page.getByRole("link", { name: flow.start }).click();
  await expect.poll(() => keyEvents(page)).toEqual([["start_path", {}]]);
  expect((await dataLayer(page)).filter((c) => c[1] === "page_view")).toHaveLength(0);

  await page.goto("/roadmaps/web-development");
  await page.getByRole("button", { name: new RegExp(flow.share) }).click();
  await page.getByRole("menuitem", { name: flow.copy }).click();
  await expect.poll(() => keyEvents(page)).toEqual([["share", { channel: "copy" }]]);

  const recorded = JSON.stringify(await dataLayer(page)) + googleRequests.join(" ");
  expect(recorded).not.toContain(email);
  expect(recorded).not.toContain("Nour");
});
