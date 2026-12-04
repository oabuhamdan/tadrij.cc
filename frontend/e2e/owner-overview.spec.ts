/** Journeys of the owner panel guard and the path owner overview (owner-overview features owner-access and path-overview, screen O01) in Arabic and English, as the seeded owner Layla. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, addressPrefix, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    title: "لوحة مالك المسار · تدريج",
    greeting: "أهلاً ليلى",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    noneTitle: "لا شيء ينتظرك اليوم",
    period: "الفترة",
    periods: ["7 أيام", "30 يوماً", "90 يوماً"],
    kpiList: "الأرقام الرئيسية",
    kpiLabels: ["طلاب المسار", "نشطون هذا الأسبوع", "أنهوا أول موضوع", "مستويات أُنجزت"],
    health: "صحّة المسار، محطة بمحطة",
    trail: "محطات المسار بترتيب الطريق",
    selected: "المحطة المحدّدة",
    openEditor: "افتحها في المحرّر",
    risk: "قد يتوقّفون قريباً",
    profile: "الملف",
    nobody: "لم يتوقّف أحد",
    session: "جلستك القادمة",
    allSessions: "كل جلساتي",
    noStudents: "لا طلاب بعد",
    errorTitle: "تعذّر تحميل النظرة العامة",
    retry: "أعد المحاولة",
  },
  en: {
    title: "Path owner overview · Tadrij",
    greeting: "Welcome ليلى",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    noneTitle: "Nothing needs you today",
    period: "Period",
    periods: ["7 days", "30 days", "90 days"],
    kpiList: "Key numbers",
    kpiLabels: ["Path students", "Active this week", "Finished the first topic", "Levels finished"],
    health: "Path health, stop by stop",
    trail: "Stops of the path in route order",
    selected: "Selected stop",
    openEditor: "Open in the editor",
    risk: "They may stop soon",
    profile: "Profile",
    nobody: "Nobody has stopped",
    session: "Your next session",
    allSessions: "All my sessions",
    noStudents: "No students yet",
    errorTitle: "The overview could not load",
    retry: "Try again",
  },
} as const;

const PHONE = { width: 390, height: 844 };
const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const API = "**/api/owner/paths/*/overview*";
const PATH = "web-development";

/** Signs in as a seeded demo account through the API (cookies land in the page's context). */
async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** Waits for the entrance animations so the contrast check never sees a card half transparent. */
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
  days: number;
  kpis: Record<"students" | "active" | "first_topic" | "levels_finished", { value: number; change: number | null }>;
  attention: { kind: string; count: number }[];
  health: { slug: string; title: { ar: string; en: string }; state: string }[];
  at_risk: { total: number; items: { student_id: number; name: string }[] };
  next_session: { title: { ar: string; en: string } } | null;
}

async function overviewOf(page: Page, days = 30): Promise<OverviewBody> {
  const response = await page.request.get(`/api/owner/paths/${PATH}/overview?days=${days}`);
  expect(response.status()).toBe(200);
  return (await response.json()) as OverviewBody;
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

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard on /owner and no request to the overview`, async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route(API, (route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/owner");
    await expect(page.getByRole("heading", { name: email ? copy.noAccessTitle : copy.signInTitle })).toBeVisible();
    await expect(page.getByRole("heading", { name: copy.health })).toHaveCount(0);
    expect(requested).toBe(false);
  });
}

test.describe("as the seeded owner Layla", () => {
  test.beforeEach(async ({ page }) => {
    await signInAs(page, "layla@tadrij.example");
  });

  test("the overview shows the real numbers, the attention tiles, the health trail, the stalled students and the next session", async ({ page, lang }) => {
    const copy = COPY[lang];
    const body = await overviewOf(page);
    await page.goto("/owner");
    await expect(page).toHaveTitle(copy.title);
    await expect(page.locator("html")).toHaveAttribute("dir", lang === "ar" ? "rtl" : "ltr");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.greeting);
    await expect(page.getByRole("complementary").locator("[aria-current='page']")).toHaveAttribute("href", inLanguage("/owner"));

    const periods = page.getByRole("group", { name: copy.period }).getByRole("button");
    await expect(periods).toHaveText([...copy.periods]);
    await expect(periods.nth(1)).toHaveAttribute("aria-pressed", "true");

    const things = body.attention.reduce((sum, item) => sum + item.count, 0);
    const hero = page.getByRole("region").filter({ has: page.locator("#overview-hero") });
    await expect(hero.getByRole("heading")).toContainText(things > 0 ? String(things) : copy.noneTitle);
    await expect(hero.getByRole("link")).toHaveCount(body.attention.filter((item) => item.count > 0).length);
    await expect(page.getByText(/\[.*\]|دقيقة من وقتك|minutes/)).toHaveCount(0);

    const cards = page.getByRole("list", { name: copy.kpiList }).getByRole("listitem");
    await expect(cards).toHaveCount(4);
    for (const [index, key] of (["students", "active", "first_topic", "levels_finished"] as const).entries()) {
      await expect(cards.nth(index)).toContainText(copy.kpiLabels[index] ?? "");
      await expect(cards.nth(index)).toContainText(`${body.kpis[key].value}${key === "first_topic" ? "%" : ""}`);
    }

    await expect(page.getByRole("heading", { name: copy.health })).toBeVisible();
    const stops = page.getByRole("list", { name: copy.trail }).getByRole("button");
    await expect(stops).toHaveCount(body.health.length);
    const risk = page.getByRole("region", { name: copy.risk });
    await expect(risk.getByRole("listitem")).toHaveCount(body.at_risk.items.length);
    await expect(risk.getByRole("link", { name: new RegExp(`${copy.profile}|\\(${body.at_risk.total}\\)`) }).first()).toBeVisible();
    await expect(page.getByRole("region", { name: copy.session })).toBeVisible();
    await expect(page.getByRole("link", { name: copy.allSessions })).toHaveAttribute("href", inLanguage("/owner/live"));
    await settle(page);
    await expectNoSeriousA11yViolations(page);
  });

  test("the period buttons write ?days= and reload the numbers; a reload keeps the choice", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/owner");
    const periods = page.getByRole("group", { name: copy.period }).getByRole("button");
    await expect(periods.nth(1)).toHaveAttribute("aria-pressed", "true");
    const seven = page.waitForRequest((request) => request.url().includes("/overview?days=7"));
    await periods.nth(0).click();
    await seven;
    await expect(page).toHaveURL(/[?&]days=7/);
    await expect(periods.nth(0)).toHaveAttribute("aria-pressed", "true");
    const body = await overviewOf(page, 7);
    const cards = page.getByRole("list", { name: copy.kpiList }).getByRole("listitem");
    await expect(cards.nth(3)).toContainText(String(body.kpis.levels_finished.value));
    await periods.nth(2).click();
    await expect(page).toHaveURL(/[?&]days=90/);
    await page.reload();
    await expect(periods.nth(2)).toHaveAttribute("aria-pressed", "true");
  });

  test("a stop of the trail shows its levels and the editor link, and the choice is kept in ?stop=", async ({ page, lang }) => {
    const copy = COPY[lang];
    const body = await overviewOf(page);
    await page.goto("/owner");
    const stops = page.getByRole("list", { name: copy.trail }).getByRole("button");
    const target = body.health[0];
    expect(target).toBeDefined();
    await stops.first().click();
    await expect(stops.first()).toHaveAttribute("aria-pressed", "true");
    await expect(page).toHaveURL(new RegExp(`[?&]stop=${target?.slug ?? ""}`));
    const box = page.getByRole("region", { name: copy.selected });
    await expect(box.getByRole("strong").or(box.locator("strong")).first()).toContainText(target?.title[lang] ?? "");
    await expect(box.getByRole("listitem")).toHaveCount(3);
    await expect(box.getByRole("link", { name: copy.openEditor })).toHaveAttribute("href", new RegExp(`^${addressPrefix()}/owner/editor\\?path=${PATH}&topic=${target?.slug ?? ""}`));
    await page.reload();
    await expect(stops.first()).toHaveAttribute("aria-pressed", "true");
  });

  test("the stalled list links to the risk group and to a student's profile", async ({ page, lang }) => {
    const copy = COPY[lang];
    const body = await overviewOf(page);
    const first = body.at_risk.items[0];
    await page.goto("/owner");
    const risk = page.getByRole("region", { name: copy.risk });
    if (body.at_risk.total > 0 && first) {
      await expect(risk.getByRole("link", { name: new RegExp(`${body.at_risk.total}`) })).toHaveAttribute("href", inLanguage(`/owner/students?path=${PATH}&group=risk`));
      await expect(risk.getByRole("link", { name: new RegExp(first.name) })).toHaveAttribute("href", inLanguage(`/owner/students?path=${PATH}&student=${first.student_id}`));
    } else {
      await expect(risk.getByText(copy.nobody)).toBeVisible();
    }
  });

  test("nothing to do, nobody stopped and no session show the empty states", async ({ page, lang }) => {
    const copy = COPY[lang];
    await serveEdited(page, (body) => {
      body.attention = [];
      body.at_risk = { total: 0, items: [] };
      body.next_session = null;
      body.kpis.students = { ...body.kpis.students, value: 0 };
    });
    await page.goto("/owner");
    await expect(page.getByRole("heading", { name: copy.noneTitle })).toBeVisible();
    await expect(page.getByText(copy.noStudents).first()).toBeVisible();
    await expect(page.getByText(copy.nobody)).toBeVisible();
    await settle(page);
    await expectNoSeriousA11yViolations(page);
  });

  test.describe("when the numbers cannot load", () => {
    test.use({ expectedConsoleErrors: [/status of 500/] });

    test("the error offers a retry that loads them", async ({ page, lang }) => {
      const copy = COPY[lang];
      let fail = true;
      await page.route(API, (route) =>
        fail ? route.fulfill({ status: 500, json: { code: "server_error", message: "x", fields: {} } }) : route.continue(),
      );
      await page.goto("/owner");
      await expect(page.getByRole("heading", { name: copy.errorTitle })).toBeVisible();
      fail = false;
      await page.getByRole("button", { name: copy.retry }).click();
      await expect(page.getByRole("heading", { name: copy.health })).toBeVisible();
    });
  });

  test("at 1440px no key-number label is cut off and each sparkline keeps clear of its value", async ({ page, lang }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/owner");
    const cards = page.getByRole("list", { name: COPY[lang].kpiList }).getByRole("listitem");
    await expect(cards).toHaveCount(4);
    await settle(page);
    for (let index = 0; index < 4; index += 1) {
      const card = cards.nth(index);
      const label = card.locator("span").first().locator("span").first();
      const clipped = await label.evaluate((element) => element.scrollWidth > element.clientWidth);
      expect(clipped, `label ${index} fits`).toBe(false);
      const gap = await card.evaluate((element) => {
        const spark = element.querySelector("svg")?.getBoundingClientRect();
        const value = element.querySelector("strong")?.getBoundingClientRect();
        if (!spark || !value) return 99;
        return Math.min(Math.abs(spark.left - value.right), Math.abs(value.left - spark.right));
      });
      expect(gap, `sparkline ${index} clear of the value`).toBeGreaterThanOrEqual(8);
    }
  });

  test("a phone has no horizontal page scroll", async ({ page, lang }) => {
    await page.setViewportSize(PHONE);
    await page.goto("/owner");
    await expect(page.getByRole("heading", { name: COPY[lang].health })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
  });
});
