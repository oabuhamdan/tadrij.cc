/**
 * Journeys of "Site sections" (roadmap item 25): an admin hides Courses and Live sessions, visitors
 * lose the links and the pages, and Roadmaps stays locked. Runs in the `sections-*` projects, after
 * every other spec, and shows the sections again in afterAll.
 */
import type { APIRequestContext, Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

const COPY = {
  en: {
    heading: "Site sections",
    show: (name: string) => `Show ${name}`,
    courses: "Courses",
    live: "Live sessions",
    navCourses: "Courses",
    navLive: "Live Training",
    navCalendar: "Our Calendar",
    navTrainers: "Trainers",
    hiddenNow: (name: string) => `${name} is now hidden`,
    needsLive: "Hidden because Live sessions is hidden",
    always: "Always visible",
    notFound: "Page not found",
  },
  ar: {
    heading: "أقسام الموقع",
    show: (name: string) => `إظهار ${name}`,
    courses: "الدورات",
    live: "الجلسات المباشرة",
    navCourses: "الدورات",
    navLive: "التدريب المباشر",
    navCalendar: "تقويمنا",
    navTrainers: "المدرّبون",
    hiddenNow: (name: string) => `${name} أصبح مخفياً`,
    needsLive: "مخفي لأن الجلسات المباشرة مخفية",
    always: "ظاهر دائماً",
    notFound: "الصفحة غير موجودة",
  },
} satisfies Record<Language, Record<string, unknown>>;

/** Signs in as the seeded admin through the API (cookies land in the request's context). */
async function signInAdmin(request: APIRequestContext): Promise<void> {
  const csrf = (await (await request.get("/api/csrf")).json()) as { token: string };
  const response = await request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email: "muna@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function setVisible(request: APIRequestContext, key: string, visible: boolean): Promise<void> {
  const csrf = (await (await request.get("/api/csrf")).json()) as { token: string };
  const response = await request.put(`/api/admin/site-sections/${key}`, {
    headers: { "X-CSRF-Token": csrf.token },
    data: { visible },
  });
  expect(response.status()).toBe(200);
}

test.afterAll(async ({ playwright, baseURL }) => {
  const request = await playwright.request.newContext({ baseURL });
  await signInAdmin(request);
  for (const key of ["courses", "live"]) await setVisible(request, key, true);
  await request.dispose();
});

async function signedInAdminPage(page: Page): Promise<void> {
  await signInAdmin(page.request);
}

test("admin hides Courses and Live; visitors lose their links and pages", async ({ page, browser, lang, baseURL }) => {
  const copy = COPY[lang];
  await signedInAdminPage(page);
  await page.goto(inLanguage("/admin/sections"));
  await expect(page.getByRole("heading", { level: 1, name: copy.heading })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await expect(page.getByRole("switch", { name: copy.show("Roadmaps").replace("Roadmaps", lang === "en" ? "Roadmaps" : "المسارات") })).toBeDisabled();
  await expect(page.getByText(copy.always)).toBeVisible();

  for (const name of [copy.courses, copy.live]) {
    const toggle = page.getByRole("switch", { name: copy.show(name) });
    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-checked", "false");
    await expect(page.getByText(copy.hiddenNow(name))).toBeAttached();
  }
  await expect(page.getByText(copy.needsLive)).toBeVisible();

  const visitor = await browser.newContext({ baseURL, locale: lang, storageState: { cookies: [], origins: [{ origin: baseURL ?? "", localStorage: [{ name: "tadrij.lang", value: lang }] }] } });
  const guest = await visitor.newPage();
  await guest.goto(inLanguage("/"));
  const nav = guest.getByRole("navigation", { name: /^(Main navigation|التنقّل الرئيسي)$/ });
  await expect(nav.getByRole("link", { name: copy.navTrainers })).toBeVisible();
  for (const hidden of [copy.navCourses, copy.navLive, copy.navCalendar]) {
    await expect(guest.getByRole("link", { name: hidden, exact: true })).toHaveCount(0);
  }
  for (const path of ["/courses", "/live", "/calendar"]) {
    await guest.goto(inLanguage(path));
    await expect(guest.getByRole("heading", { level: 1, name: copy.notFound })).toBeVisible();
  }
  const sitemap = await (await guest.request.get("/api/seo/sitemap.xml")).text();
  expect(sitemap).not.toContain("/courses");
  await visitor.close();

  // an admin still reaches the hidden page
  await page.goto(inLanguage("/courses"));
  await expect(page.getByRole("heading", { level: 1, name: copy.notFound })).toHaveCount(0);
});
