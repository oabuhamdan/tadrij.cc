/** Journeys of the admin Control panel statistics (admin-users feature 4, screen A01) in Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    title: "لوحة التحكّم · تدريج",
    greeting: "مساء الخير يا منى",
    period: "الفترة",
    periods: ["7 أيام", "30 يوماً", "90 يوماً"],
    kpiList: "الأرقام الرئيسية",
    chartTitle: "النشاط اليومي",
    chartLabel: /آخر 30 يوماً/,
    people: "من على تدريج",
    paths: "صحّة المسارات",
    webPath: "تطوير الويب",
    noOwner: "بلا مالك بعد",
    manage: "إدارة المسارات",
    decision: "يحتاج قرارك",
    none: "لا شيء يحتاج قرارك",
    noneHeadline: "لا شيء يحتاج قرارك الآن.",
    waiting: "دورتان بانتظار الموافقة",
    errorTitle: "تعذّر تحميل الإحصائيات",
    retry: "أعد المحاولة",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    content: "الدورات والجلسات",
  },
  en: {
    title: "Control panel · Tadrij",
    greeting: "Good evening, منى",
    period: "Period",
    periods: ["7 days", "30 days", "90 days"],
    kpiList: "Key numbers",
    chartTitle: "Daily activity",
    chartLabel: /last 30 days/,
    people: "Who is on Tadrij",
    paths: "Path health",
    webPath: "Web Development",
    noOwner: "No owner yet",
    manage: "Manage paths",
    decision: "Needs your decision",
    none: "Nothing needs your decision",
    noneHeadline: "Nothing needs your decision right now.",
    waiting: "2 courses waiting for approval",
    errorTitle: "The statistics did not load",
    retry: "Try again",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    content: "Courses and sessions",
  },
} as const;

const PHONE = { width: 390, height: 844 };
const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const API = "**/api/admin/overview*";

/** Signs in as a seeded demo account through the API (cookies land in the page's context). */
async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** Waits for the entrance animations (fade, draw, grow) so the contrast check never sees a card half transparent. */
async function settle(page: Page): Promise<void> {
  await page.evaluate(() =>
    Promise.all(
      document
        .getAnimations()
        .filter((animation) => animation.effect?.getComputedTiming().iterations !== Infinity)
        .map((animation) => animation.finished),
    ),
  );
}

interface OverviewBody {
  attention: { courses_in_review: number };
  paths: { owner: unknown }[];
  kpis: Record<string, { change: number | null; change_is_percent: boolean }>;
}

/** The real answer, edited by `change`, served in place of the API's for every overview request. */
async function serveEdited(page: Page, change: (body: OverviewBody) => void): Promise<void> {
  await page.route(API, async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as OverviewBody;
    change(body);
    await route.fulfill({ response, json: body });
  });
}

test.describe("as the seeded admin", () => {
  test.beforeEach(async ({ page }) => {
    await signInAs(page, "muna@tadrij.example");
  });

  test("the overview greets the admin and shows the numbers, chart, people, paths and an empty decision card", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    // The seed now holds two courses waiting for approval (admin-content); this journey is the quiet state.
    await serveEdited(page, (body) => {
      body.attention.courses_in_review = 0;
    });
    await page.goto("/admin");
    await expect(page).toHaveTitle(copy.title);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.greeting);
    await expect(
      page.getByRole("complementary").locator("[aria-current='page']"),
    ).toHaveAttribute("href", inLanguage("/admin"));

    const periods = page.getByRole("group", { name: copy.period }).getByRole("button");
    await expect(periods).toHaveText([...copy.periods]);
    await expect(periods.nth(1)).toHaveAttribute("aria-pressed", "true");

    const cards = page.getByRole("list", { name: copy.kpiList }).getByRole("listitem");
    await expect(cards).toHaveCount(4);
    // Other journeys sign up accounts, so the total is the API's, read as the signed-in admin.
    const users = await page.request.get("/api/admin/users?limit=1");
    expect(users.ok()).toBe(true);
    const { counts } = (await users.json()) as { counts: { all: number } };
    await expect(cards.first()).toContainText(String(counts.all));

    await expect(page.getByRole("heading", { name: copy.chartTitle })).toBeVisible();
    await expect(page.getByRole("img", { name: copy.chartLabel })).toBeVisible();

    const people = page.getByRole("region", { name: copy.people });
    await expect(people.getByRole("listitem")).toHaveCount(4);

    const web = page.getByRole("row").filter({ hasText: copy.webPath });
    await expect(web).toBeVisible();
    await expect(page.getByRole("link", { name: copy.manage })).toHaveAttribute("href", inLanguage("/admin/paths"));

    await expect(page.getByText(copy.noneHeadline)).toBeVisible();
    await expect(
      page.getByRole("region", { name: copy.decision }).getByText(copy.none),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: new RegExp(copy.content) })).not.toContainText(/\d/);
    await settle(page);
    await expectNoSeriousA11yViolations(page);
  });

  test("the period buttons write ?days= and reload the numbers", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/admin");
    const periods = page.getByRole("group", { name: copy.period }).getByRole("button");
    await expect(periods.nth(1)).toHaveAttribute("aria-pressed", "true");

    const seven = page.waitForRequest((request) => request.url().includes("/api/admin/overview?days=7"));
    await periods.nth(0).click();
    await seven;
    await expect(page).toHaveURL(/[?&]days=7/);
    await expect(periods.nth(0)).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("img", { name: /7/ }).first()).toBeVisible();

    await periods.nth(2).click();
    await expect(page).toHaveURL(/[?&]days=90/);
    await expect(page.getByRole("img", { name: /90/ }).first()).toBeVisible();
    await page.reload();
    await expect(periods.nth(2)).toHaveAttribute("aria-pressed", "true");
  });

  test("a path without an owner, courses waiting and a drop in numbers show as designed", async ({ page, lang }) => {
    const copy = COPY[lang];
    await serveEdited(page, (body) => {
      body.attention.courses_in_review = 2;
      const first = body.paths[0];
      if (first) first.owner = null;
      body.kpis["lessons_finished"] = { ...body.kpis["lessons_finished"], change: -3, change_is_percent: true };
      body.kpis["courses_tracked"] = { ...body.kpis["courses_tracked"], change: null, change_is_percent: true };
    });
    await page.goto("/admin");
    await expect(page.getByText(copy.noOwner).first()).toBeVisible();
    const row = page.getByRole("region", { name: copy.decision }).getByRole("link", { name: new RegExp(copy.waiting) });
    await expect(row).toHaveAttribute("href", inLanguage("/admin/content"));
    await expect(page.getByRole("link", { name: new RegExp(copy.content) })).toContainText("2");
    await expect(page.getByRole("list", { name: copy.kpiList })).toContainText("-3%");
    await settle(page);
    await expectNoSeriousA11yViolations(page);
  });

  test.describe("when the numbers cannot load", () => {
    test.use({ expectedConsoleErrors: [/status of 500/] });

    test("the error offers a retry that loads them", async ({ page, lang }) => {
      const copy = COPY[lang];
      let fail = true;
      await page.route(API, (route) =>
        fail
          ? route.fulfill({ status: 500, json: { code: "server_error", message: "x", fields: {} } })
          : route.continue(),
      );
      await page.goto("/admin");
      await expect(page.getByRole("heading", { name: copy.errorTitle })).toBeVisible();
      fail = false;
      await page.getByRole("button", { name: copy.retry }).click();
      await expect(page.getByRole("heading", { name: copy.paths })).toBeVisible();
    });
  });

  test("a phone has no horizontal page scroll", async ({ page, lang }) => {
    await page.setViewportSize(PHONE);
    await page.goto("/admin");
    await expect(page.getByRole("heading", { name: COPY[lang].paths })).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
  });
});

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard and no request to the overview`, async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route(API, (route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/admin");
    await expect(
      page.getByRole("heading", { name: email ? copy.noAccessTitle : copy.signInTitle }),
    ).toBeVisible();
    expect(requested).toBe(false);
  });
}
