/**
 * Journeys of the A05 path cards and all-contributions table (admin-content feature contribution-overview),
 * in Arabic and English. Nothing here writes to the seeded data: the pager and the restore run on
 * answers intercepted from the table endpoint.
 */
import type { Page, Route } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    table: "كل المساهمات",
    status: "الحالة",
    all: "الكل",
    inReview: "قيد المراجعة",
    accepted: "مقبولة",
    hidden: "مخفية",
    chipInReview: "قيد المراجعة",
    chipHidden: "مخفية",
    restore: (title: string) => `استعادة: ${title}`,
    restored: "استُعيدت: تظهر في المسار من جديد",
    next: "التالي",
    range: (from: number, to: number, total: number) => `عرض ${from} إلى ${to} من ${total}`,
    cardsError: "تعذّر تحميل بطاقات المسارات",
    tableError: "تعذّر تحميل المساهمات",
    emptyTitle: "لا مساهمات هنا",
    retry: "أعد المحاولة",
    rate: "نسبة القبول",
    owner: "المالك:",
  },
  en: {
    table: "All contributions",
    status: "Status",
    all: "All",
    inReview: "In review",
    accepted: "Accepted",
    hidden: "Hidden",
    chipInReview: "In review",
    chipHidden: "Hidden",
    restore: (title: string) => `Restore: ${title}`,
    restored: "Restored: it shows on the path again",
    next: "Next",
    range: (from: number, to: number, total: number) => `Showing ${from} to ${to} of ${total}`,
    cardsError: "Path cards could not load",
    tableError: "Contributions could not load",
    emptyTitle: "No contributions here",
    retry: "Try again",
    rate: "Acceptance rate",
    owner: "Owner:",
  },
} as const;

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const TABLE = "**/api/admin/contributions?*";
const CARDS = "**/api/admin/contributions/paths*";

async function signInAsAdmin(page: Page): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email: "muna@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

function fakeRow(id: number, state: string, title = `Fake contribution ${id}`) {
  return {
    id,
    title,
    author: { name: "Nour" },
    path: { slug: "web-development", title: { en: "Web development", ar: "تطوير الويب" } },
    topic: { slug: "react", title: { en: "React", ar: "React" } },
    state,
    date: "2026-10-01T10:00:00Z",
  };
}

test("cards and the status pills keep the filter in the address", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAsAdmin(page);
  await page.goto("/admin/contributions");
  await expect(page.getByText(copy.rate).first()).toBeVisible();
  await expect(page.getByText(copy.owner).first()).toBeVisible();
  const group = page.getByRole("group", { name: copy.status });
  await expect(group.getByRole("button", { name: copy.all })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("table")).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await group.getByRole("button", { name: copy.inReview }).click();
  await expect(page).toHaveURL(/status=in_review/);
  await expect(group.getByRole("button", { name: copy.inReview })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("table")).toBeVisible();
  const chips = page.getByRole("table").locator("tbody tr td:nth-child(4)");
  await expect(chips.first()).toHaveText(copy.chipInReview);
  for (const text of await chips.allTextContents()) expect(text).toBe(copy.chipInReview);

  await page.reload();
  await expect(group.getByRole("button", { name: copy.inReview })).toHaveAttribute("aria-pressed", "true");
  await group.getByRole("button", { name: copy.all }).click();
  await expect(page).not.toHaveURL(/status=/);
});

test("the pager moves through pages and the address follows", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAsAdmin(page);
  await page.route(TABLE, (route: Route) => {
    const offset = Number(new URL(route.request().url()).searchParams.get("offset") ?? "0");
    const count = Math.min(10, 23 - offset);
    const items = Array.from({ length: count }, (_, i) => fakeRow(offset + i + 1, "accepted"));
    return route.fulfill({ json: { items, total: 23, limit: 10, offset } });
  });
  await page.goto("/admin/contributions");
  await expect(page.getByText(copy.range(1, 10, 23))).toBeVisible();
  await page.getByRole("button", { name: copy.next }).click();
  await expect(page).toHaveURL(/page=2/);
  await expect(page.getByText(copy.range(11, 20, 23))).toBeVisible();
  await page.getByRole("button", { name: copy.next }).click();
  await expect(page.getByText(copy.range(21, 23, 23))).toBeVisible();
  await expect(page.getByRole("button", { name: copy.next })).toBeDisabled();
});

test("a hidden row is restored from the table and the reports refresh", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  const title = "Hidden sample";
  let restored = false;
  let reportsFetches = 0;
  await signInAsAdmin(page);
  await page.route(TABLE, (route: Route) => {
    const status = new URL(route.request().url()).searchParams.get("status");
    const items = status === "hidden" && !restored ? [fakeRow(900, "hidden", title)] : [];
    return route.fulfill({ json: { items, total: items.length, limit: 10, offset: 0 } });
  });
  await page.route("**/api/admin/contributions/900/restore", (route: Route) => {
    restored = true;
    return route.fulfill({ json: { id: 900, hidden: false } });
  });
  await page.route("**/api/admin/reports*", (route: Route) => {
    reportsFetches += 1;
    return route.continue();
  });
  await page.goto("/admin/contributions?status=hidden");
  const row = page.getByRole("row").filter({ hasText: title });
  await expect(row.getByText(copy.chipHidden, { exact: true })).toBeVisible();
  await expect(page.getByRole("table")).toHaveCSS("min-inline-size", "760px");
  const before = reportsFetches;
  await page.getByRole("button", { name: copy.restore(title) }).click();
  await expect(page.getByText(copy.restored)).toBeVisible();
  await expect(page.getByRole("heading", { name: copy.emptyTitle })).toBeVisible();
  await expect.poll(() => reportsFetches).toBeGreaterThan(before);
});

test.describe("narrow screens and failures", () => {
  test.use({ viewport: { width: 600, height: 900 }, expectedConsoleErrors: [/status of 500/] });

  test("the table scrolls inside its region, not the page", async ({ page }: { page: Page }) => {
    await signInAsAdmin(page);
    await page.goto("/admin/contributions");
    await expect(page.getByRole("table")).toBeVisible();
    const sizes = await page.evaluate(() => {
      const region = document.querySelector('[role="region"]');
      return {
        regionScrolls: region ? region.scrollWidth > region.clientWidth : false,
        pageScrolls: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      };
    });
    expect(sizes.regionScrolls).toBe(true);
    expect(sizes.pageScrolls).toBe(false);
  });

  test("each block shows its error and retries on its own", async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    await signInAsAdmin(page);
    let failing = true;
    const fail = (route: Route) =>
      failing
        ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } })
        : route.continue();
    await page.route(CARDS, fail);
    await page.route(TABLE, fail);
    await page.goto("/admin/contributions");
    await expect(page.getByRole("heading", { name: copy.cardsError })).toBeVisible();
    await expect(page.getByRole("heading", { name: copy.tableError })).toBeVisible();
    failing = false;
    await page.getByRole("button", { name: copy.retry }).first().click();
    await expect(page.getByRole("heading", { name: copy.cardsError })).toBeHidden();
    await expect(page.getByRole("heading", { name: copy.tableError })).toBeVisible();
  });
});
