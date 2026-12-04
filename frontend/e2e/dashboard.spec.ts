/** Journeys of the student's dashboard `/dashboard` (dashboard feature, screen S02) in Arabic and English; frozen clock Tue 20 Oct 2026 17:00 Amman. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    greeting: /^نهارك سعيد يا (Nour|نور)/,
    continue: "تابع من حيث توقفت",
    stops: "محطّاتك",
    paths: "مساراتي",
    session: "جلستك القادمة",
    add: "أضف مساراً",
    complete: "علّم هذا المستوى كمكتمل",
    javascriptTitle: "أساسيات JavaScript",
    levelDone: "أكملت هذا المستوى",
    name: "طالب",
    emptyTitle: "اختر مسارك الأول",
    browse: "تصفّح المسارات",
    live: "شاهد التدريب المباشر",
    errorTitle: "تعذّر تحميل لوحتك",
    hours: "ساعات أسبوعية",
    goal4: "4 ساعات",
    learned: /^تعلّمت (ساعة واحدة|\d+ ساعات|\d+ ساعة) من 4\./,
  },
  en: {
    signInTitle: "Sign in to open your panel",
    greeting: /^Good afternoon (Nour|نور)/,
    continue: "Continue from where you left off",
    stops: "Your stops",
    paths: "My paths",
    session: "Your next session",
    add: "Add a path",
    complete: "Mark this level complete",
    javascriptTitle: "JavaScript basics",
    levelDone: "You completed this level",
    name: "Student",
    emptyTitle: "Pick your first path",
    browse: "Browse roadmaps",
    live: "See live training",
    errorTitle: "We could not load your dashboard",
    hours: "Weekly hours",
    goal4: "4 hours",
    learned: /^You learned (\d+) hours? of 4\./,
  },
} as const;

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

async function csrf(page: Page): Promise<string> {
  return ((await (await page.request.get("/api/csrf")).json()) as { token: string }).token;
}

async function signInAsDemo(page: Page): Promise<void> {
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { email: "nour@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** A fresh learner (own progress) aiming for Essentials of web development, with HTML done. */
async function signUpLearner(page: Page, name: string, completeHtml = true): Promise<void> {
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { display_name: name, email: `learner-${randomUUID()}@mail.example`, password: `pw-${randomUUID()}` },
  });
  expect(created.status()).toBe(201);
  const target = await page.request.put("/api/me/paths/web-development/target", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { depth: "essentials" },
  });
  expect(target.status()).toBe(200);
  if (!completeHtml) return;
  const done = await page.request.put("/api/me/paths/web-development/topics/html/levels/essentials", {
    headers: { "X-CSRF-Token": await csrf(page) },
  });
  expect(done.status()).toBe(200);
}

/** The first number in the text of the "My paths" row of web development. */
async function webPercent(page: Page): Promise<number> {
  const text = (await page.locator(`li a[href="${inLanguage("/my/roadmap?path=web-development")}"]`).first().textContent()) ?? "";
  return Number(/(\d+)%/.exec(text)?.[1]);
}

test("a visitor at /dashboard is asked to sign in", async ({ page, lang }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: COPY[lang].signInTitle })).toBeVisible();
});

test("the seeded student sees the greeting, selects a stop and continues to the right topic", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.greeting);
  await expect(page.getByRole("heading", { name: copy.paths })).toBeVisible();
  await expect(page.getByText(copy.session, { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: copy.add })).toHaveAttribute("href", inLanguage("/roadmaps"));

  const stops = page.getByRole("list", { name: copy.stops }).getByRole("button");
  await expect(stops).toHaveCount(5);
  const pressed = page.locator('ol button[aria-pressed="true"]');
  await expect(pressed).toHaveCount(1);
  const first = stops.first();
  const heading = page.locator("section strong").first();
  const before = await heading.textContent();
  await first.click();
  await expect(first).toHaveAttribute("aria-pressed", "true");
  await expect(heading).not.toHaveText(before ?? "");
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("link", { name: copy.continue }).click();
  await expect(page).toHaveURL(/\/roadmaps\/web-development\/javascript\?level=practitioner$/);
  await expect(page.getByRole("heading", { level: 1, name: copy.javascriptTitle })).toBeVisible();
});

test("completing a level on its page raises the percent on the dashboard", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signUpLearner(page, copy.name);
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: copy.paths })).toBeVisible();
  const before = await webPercent(page);
  await page.goto("/roadmaps/web-development/javascript?level=essentials");
  await page.getByRole("button", { name: copy.complete }).click();
  await expect(page.getByText(copy.levelDone)).toBeVisible();
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: copy.paths })).toBeVisible();
  await expect.poll(() => webPercent(page)).toBeGreaterThan(before);
});

test("a learner with no path sees the empty state with links to roadmaps and live training", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  await page.route("**/api/me/dashboard", (route) =>
    route.fulfill({
      json: {
        focus: null,
        paths: [],
        next_session: null,
        deeper: null,
        weekly: { goal_hours: 6, saved: false, learned_minutes: 0, ends_at: "2026-10-24T21:00:00Z" },
      },
    }),
  );
  await page.goto("/dashboard");
  await expect(page.getByText(copy.emptyTitle, { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: copy.browse })).toHaveAttribute("href", inLanguage("/roadmaps"));
  await expect(page.getByRole("link", { name: copy.live })).toHaveAttribute("href", inLanguage("/live"));
});

test.use({ expectedConsoleErrors: [/status of 500/] });

test("a failed dashboard load shows an error and Retry loads it", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  let failing = true;
  await page.route("**/api/me/dashboard", (route) => {
    if (!failing) return route.continue();
    return route.fulfill({ status: 500, json: { code: "server_error", message: "boom", fields: {} } });
  });
  await page.goto("/dashboard");
  await expect(page.getByText(copy.errorTitle)).toBeVisible();
  failing = false;
  await page.getByRole("alert").getByRole("button").click();
  await expect(page.getByRole("heading", { name: copy.paths })).toBeVisible();
});

/** The whole hours the weekly-goal message says were learned; the goal itself (4) once it says the goal is reached. */
async function learnedHours(page: Page, lang: "ar" | "en"): Promise<number> {
  const reached = lang === "ar" ? "حقّقت" : "You reached";
  const learned = lang === "ar" ? "تعلّمت" : "You learned";
  const status = page.getByRole("status").filter({ hasText: new RegExp(`${reached}|${learned}`) }).first();
  const text = (await status.textContent({ timeout: 2000 })) ?? "";
  if (text.includes(reached)) return 4;
  if (lang === "ar" && text.includes("ساعة واحدة")) return 1;
  return Number(/(\d+)/.exec(text)?.[1]);
}

test("the weekly goal is saved at once, survives a reload and grows when a level is completed", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signUpLearner(page, copy.name, false);
  await page.goto("/dashboard");
  const group = page.getByRole("radiogroup", { name: copy.hours });
  await expect(group.getByRole("radio", { checked: true })).toHaveCount(1);
  await group.getByRole("radio", { name: copy.goal4 }).click();
  await expect(group.getByRole("radio", { name: copy.goal4 })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("status").filter({ hasText: copy.learned })).toHaveCount(1);
  await expectNoSeriousA11yViolations(page);

  await page.reload();
  await expect(page.getByRole("radiogroup", { name: copy.hours }).getByRole("radio", { name: copy.goal4 })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("status").filter({ hasText: copy.learned })).toHaveCount(1);
  const before = await learnedHours(page, lang);

  await page.goto("/roadmaps/web-development/html?level=essentials");
  await page.getByRole("button", { name: copy.complete }).click();
  await expect(page.getByText(copy.levelDone)).toBeVisible();
  await page.goto("/dashboard");
  await expect.poll(() => learnedHours(page, lang)).toBeGreaterThan(before);
});

test("a failed goal save restores the previous hours and shows the error", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signUpLearner(page, copy.name);
  await page.route("**/api/me/weekly-goal", (route) =>
    route.fulfill({ status: 500, json: { code: "server_error", message: "boom", fields: {} } }),
  );
  await page.goto("/dashboard");
  const group = page.getByRole("radiogroup", { name: copy.hours });
  await group.getByRole("radio", { name: copy.goal4 }).click();
  await expect(group.getByRole("radio", { name: copy.goal4 })).toHaveAttribute("aria-checked", "false");
  await expect(page.getByText("boom")).toBeVisible();
});
