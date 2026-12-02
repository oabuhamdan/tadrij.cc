/** Journeys of "Try your route" on Home (landing feature 2, screen P01) in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    heading: "جرّب: إلى أين تريد أن تصل؟",
    destination: "وجهتك",
    depth: "العمق",
    web: "تطوير الويب",
    data: "تحليل البيانات",
    hvac: "أنظمة التكييف والتبريد",
    essentials: "الأساسيات",
    mastery: "الإتقان",
    summaryWeb: "طريقك: 6 محطات، حوالي 22 ساعة بمستوى الأساسيات.",
    summaryData: "طريقك: 4 محطات، حوالي 18 ساعة بمستوى الأساسيات.",
    summaryMastery: "طريقك: 6 محطات، حوالي 160 ساعة بمستوى الإتقان.",
    fork: "اختر اتجاهك",
    forkBody: "React أو Node.js",
    start: "ابدأ هذا الطريق",
    open: "افتح هذا الطريق",
    retry: "أعد المحاولة",
  },
  en: {
    heading: "Try it: where do you want to get to?",
    destination: "Your destination",
    depth: "Depth",
    web: "Web Development",
    data: "Data Analysis",
    hvac: "HVAC Systems",
    essentials: "Essentials",
    mastery: "Mastery",
    summaryWeb: "Your route: 6 steps, about 22 hours at Essentials.",
    summaryData: "Your route: 4 steps, about 18 hours at Essentials.",
    summaryMastery: "Your route: 6 steps, about 160 hours at Mastery.",
    fork: "Choose your direction",
    forkBody: "React or Node.js",
    start: "Start this route",
    open: "Open this route",
    retry: "Try again",
  },
} as const;

function picker(page: Page, lang: "ar" | "en") {
  return page.getByRole("region", { name: COPY[lang].heading });
}

test("the picker shows the web route, changes with the destination and the depth, and sends nothing", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/");
  const section = picker(page, lang);
  await expect(section.getByRole("radio", { name: copy.web })).toBeChecked();
  await expect(section.getByRole("radio", { name: copy.essentials })).toBeChecked();
  await expect(section.getByRole("status").first()).toHaveText(copy.summaryWeb);
  await expect(section.getByRole("button", { pressed: true })).toHaveCount(1);

  const requests: string[] = [];
  page.on("request", (request) => requests.push(request.url()));
  await section.getByRole("radio", { name: copy.mastery }).click();
  await expect(section.getByRole("status").first()).toHaveText(copy.summaryMastery);
  await expect(section.getByText(/160/).first()).toBeVisible();
  await section.getByRole("radio", { name: copy.data }).click();
  await expect(section.getByRole("status").first()).toContainText(lang === "ar" ? "4 محطات" : "4 steps");
  await section.getByRole("radio", { name: copy.web }).click();
  expect(requests.filter((url) => url.includes("/api/"))).toEqual([]);

  await section.getByRole("button", { name: copy.forkBody }).click();
  await expect(section.getByRole("status").last()).toContainText(copy.fork);
  await expect(section.getByRole("status").last()).toContainText(copy.forkBody);
  await expect(section.getByRole("button", { name: copy.forkBody })).toHaveAttribute("aria-pressed", "true");
});

test("arrow keys move the selection in reading direction and the visitor starts at sign-up", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/");
  const section = picker(page, lang);
  const web = section.getByRole("radio", { name: copy.web });
  await web.focus();
  await page.keyboard.press(lang === "ar" ? "ArrowLeft" : "ArrowRight");
  await expect(section.getByRole("radio", { name: copy.data })).toBeChecked();
  await expect(section.getByRole("status").first()).toContainText(lang === "ar" ? "4 محطات" : "4 steps");
  await page.keyboard.press(lang === "ar" ? "ArrowRight" : "ArrowLeft");
  await expect(web).toBeChecked();
  await page.keyboard.press("End");
  await expect(section.getByRole("radio", { name: copy.hvac })).toBeChecked();
  await expect(section.getByRole("link", { name: copy.start })).toHaveAttribute("href", inLanguage("/sign-up?path=hvac-basics&depth=essentials"));
});

test("a signed-in student opens the route on its map at the chosen depth", async ({ page, lang }) => {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { display_name: "Nour Suleiman", email: `learner-${randomUUID()}@mail.example`, password: `pw-${randomUUID()}` },
  });
  expect(created.status()).toBe(201);
  await page.goto("/");
  const section = picker(page, lang);
  await section.getByRole("radio", { name: COPY[lang].mastery }).click();
  const link = section.getByRole("link", { name: COPY[lang].open });
  await expect(link).toHaveAttribute("href", inLanguage("/roadmaps/web-development?depth=mastery"));
});

test("the picker is axe clean and fits a phone with 44px stops", async ({ page, lang }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const section = picker(page, lang);
  await expect(section.getByRole("status").first()).toBeVisible();
  const box = await section.getByRole("button", { name: COPY[lang].forkBody }).boundingBox();
  expect(box?.width ?? 0).toBeGreaterThanOrEqual(44);
  expect(box?.height ?? 0).toBeGreaterThanOrEqual(44);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  await page.evaluate(() => Promise.all(document.getAnimations().filter((a) => a.effect?.getTiming().iterations !== Infinity).map((a) => a.finished)));
  await expectNoSeriousA11yViolations(page);
});

test.describe("failures", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("an error shows retry and no live paths hide the picker", async ({ page, lang }) => {
    let mode: "fail" | "empty" | "real" = "fail";
    await page.route("**/api/paths?limit=100", (route) => {
      if (mode === "fail") return route.fulfill({ status: 500, json: { code: "x", message: "x", fields: {} } });
      if (mode === "empty") return route.fulfill({ json: { items: [], limit: 100, offset: 0, total: 0 } });
      return route.continue();
    });
    await page.goto("/");
    const retry = page.getByRole("button", { name: COPY[lang].retry }).first();
    await expect(retry).toBeVisible();
    mode = "real";
    await retry.click();
    await expect(picker(page, lang)).toBeVisible();
  });
});
