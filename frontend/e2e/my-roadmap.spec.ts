/** Journeys of the student's page `/my/roadmap` (my-roadmap feature my-map, screen S03) in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    title: "تطوير الويب · مسار",
    crumb: "مساري: تطوير الويب",
    back: "لوحتي",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    progress: "التقدّم في المسار",
    towardPractitioner: "نحو «التمكّن»",
    towardEssentials: "نحو «الأساسيات»",
    towardMastery: "نحو «الإتقان»",
    depthGroup: "إلى أي عمق تريد أن تصل؟",
    mastery: "الإتقان",
    toast: "هدفك الآن «الإتقان». يمكنك تغييره في أي وقت.",
    continuePrefix: "تابع:",
    done: "مكتمل",
    available: "متاح",
    locked: "مقفل",
    listTab: "قائمة",
    startHere: "ابدأ من هنا",
    emptyTitle: "لا يوجد مسار مفتوح بعد",
    browse: "تصفّح المسارات",
    name: "طالب",
  },
  en: {
    title: "Web Development · Masar",
    crumb: "My roadmap: Web Development",
    back: "Dashboard",
    signInTitle: "Sign in to open your panel",
    progress: "Progress on this path",
    towardPractitioner: "toward Practitioner",
    towardEssentials: "toward Essentials",
    towardMastery: "toward Mastery",
    depthGroup: "How deep do you want to go?",
    mastery: "Mastery",
    toast: "Your target is now Mastery. You can change it anytime.",
    continuePrefix: "Continue:",
    done: "Completed",
    available: "Available",
    locked: "Locked",
    listTab: "List",
    startHere: "Start here",
    emptyTitle: "No live path yet",
    browse: "Browse roadmaps",
    name: "Student",
  },
} as const;

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "masar-demo-password";
const AMBER = "rgb(224, 138, 30)";

async function csrf(page: Page): Promise<string> {
  return (
    (await (await page.request.get("/api/csrf")).json()) as { token: string }
  ).token;
}

/** Signs in through the API as the seeded demo student (read-only use: rings and states). */
async function signInAsDemo(page: Page): Promise<void> {
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { email: "nour@masar.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** A fresh account (so its target and progress are its own) that has completed Essentials of HTML. */
async function signUpWithHtmlDone(page: Page, lang: Language): Promise<void> {
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: {
      display_name: COPY[lang].name,
      email: `learner-${randomUUID()}@mail.example`,
      password: `pw-${randomUUID()}`,
    },
  });
  expect(created.status()).toBe(201);
  const done = await page.request.put(
    "/api/me/paths/web-development/topics/html/levels/essentials",
    {
      headers: { "X-CSRF-Token": await csrf(page) },
    },
  );
  expect(done.status()).toBe(200);
}

/** How many ring arcs of a node are drawn in the "completed" amber. */
async function completedArcs(page: Page, slug: string): Promise<number> {
  return page
    .locator(`[data-node="${slug}"] circle`)
    .evaluateAll(
      (circles, amber) =>
        circles.filter((circle) => getComputedStyle(circle).stroke === amber)
          .length,
      AMBER,
    );
}

async function serverPercent(page: Page): Promise<number> {
  const body = (await (
    await page.request.get("/api/me/paths/web-development/progress")
  ).json()) as { percent: number };
  return body.percent;
}

test("a visitor at /my/roadmap is asked to sign in", async ({ page, lang }) => {
  await page.goto("/my/roadmap");
  await expect(
    page.getByRole("heading", { name: COPY[lang].signInTitle }),
  ).toBeVisible();
});

test("the seeded student sees the panel, progress, filled and available nodes and rings", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  await page.goto("/my/roadmap");
  await expect(page).toHaveTitle(copy.title);
  await expect(
    page.getByRole("link", { name: copy.back }).first(),
  ).toHaveAttribute("href", "/dashboard");
  await expect(page.getByText(copy.crumb, { exact: true })).toBeVisible();
  await expect(
    page.getByRole("link", { name: /^(مساري وتقدّمي|My path and progress)$/ }),
  ).toHaveAttribute("aria-current", "page");

  const bar = page.getByRole("progressbar", { name: copy.progress });
  await expect(bar).toHaveAttribute(
    "aria-valuenow",
    String(await serverPercent(page)),
  );
  await expect(
    page.getByRole("button", { name: new RegExp(`^${copy.continuePrefix}`) }),
  ).toBeVisible();

  await expect(page.locator('[data-node="html"]')).toContainText(copy.done);
  await expect(page.locator('[data-node="javascript"]')).toContainText(
    copy.done,
  );
  await expect(page.locator('[data-node="git"]')).toContainText(copy.available);
  await expect(page.locator('[data-node="react"]')).toContainText(copy.locked);
  await expect(page.getByText(copy.startHere, { exact: true })).toHaveCount(0);
  expect(await completedArcs(page, "html")).toBe(2);
  expect(await completedArcs(page, "javascript")).toBe(1);
  expect(await completedArcs(page, "git")).toBe(0);

  await page.getByRole("tab", { name: copy.listTab }).click();
  await expect(
    page
      .getByRole("list")
      .getByRole("button", { name: /Git|جيت/ })
      .first(),
  ).toContainText(copy.available);
  await page.getByRole("tab", { name: /^(الخريطة|Map)$/ }).click();
  await expectNoSeriousA11yViolations(page);
});

test("Continue opens the next topic's level in the panel", async ({
  page,
  lang,
}) => {
  await signInAsDemo(page);
  await page.goto("/my/roadmap");
  await page
    .getByRole("button", { name: new RegExp(`^${COPY[lang].continuePrefix}`) })
    .click();
  await expect(page).toHaveURL(/topic=javascript&level=practitioner/);
  await expect(
    page.getByRole("complementary", {
      name: /^(تفاصيل الموضوع|Topic details)$/,
    }),
  ).toBeVisible();
});

test("changing the target saves it, shows the toast, updates the percent and leaves the rings", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpWithHtmlDone(page, lang);
  await page.goto("/my/roadmap");
  await expect(page.getByText(copy.towardEssentials)).toBeVisible();
  expect(await completedArcs(page, "html")).toBe(1);

  await page.getByRole("radio", { name: new RegExp(copy.mastery) }).click();
  await expect(page.getByText(copy.toast)).toBeVisible();
  await expect(page.getByText(copy.towardMastery)).toBeVisible();
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.mastery) }),
  ).toBeChecked();
  const percent = await serverPercent(page);
  await expect(
    page.getByRole("progressbar", { name: copy.progress }),
  ).toHaveAttribute("aria-valuenow", String(percent));
  expect(await completedArcs(page, "html")).toBe(1);

  await page.reload();
  await expect(page.getByText(copy.towardMastery)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test.describe("server errors", () => {
  test.use({ expectedConsoleErrors: [/status of (500|404)/] });

  test("a failed save puts the switch back and shows the error", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signUpWithHtmlDone(page, lang);
    await page.goto("/my/roadmap");
    await expect(page.getByText(copy.towardEssentials)).toBeVisible();
    await page.route("**/api/me/paths/web-development/target", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "server_error", message: "x", fields: {} },
      }),
    );
    await page.getByRole("radio", { name: new RegExp(copy.mastery) }).click();
    await expect(
      page.getByRole("status").filter({ hasText: /./ }).first(),
    ).toBeVisible();
    await expect(page.getByText(copy.towardEssentials)).toBeVisible();
  });

  test("an unknown ?path shows the empty state with a link to the roadmaps", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signInAsDemo(page);
    await page.goto("/my/roadmap?path=no-such-path");
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: copy.browse })).toHaveAttribute(
      "href",
      "/roadmaps",
    );
  });
});
