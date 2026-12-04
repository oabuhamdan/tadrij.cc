/** Journeys of the Courses catalogue (courses feature 1, screen P04) in Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    title: "الدورات · تدريج",
    heading: "الدورات",
    filter: "تصفية حسب المسار",
    all: "كل الدورات",
    web: "تطوير الويب",
    data: "تحليل البيانات",
    js: "JavaScript من الصفر",
    jsBadge: "12 درساً · 4.7 س",
    gitBadge: "6 دروس · 2.5 س",
    trainer: "ليلى حدّاد",
    emptyTitle: "لا توجد دورات لهذا المسار بعد",
    errorTitle: "تعذّر تحميل الدورات",
    retry: "أعد المحاولة",
    more: "اعرض دورات أكثر",
    moreError: "تعذّر تحميل دورات أخرى.",
  },
  en: {
    title: "Courses · Tadrij",
    heading: "Courses",
    filter: "Filter by roadmap",
    all: "All courses",
    web: "Web Development",
    data: "Data Analysis",
    js: "JavaScript from Scratch",
    jsBadge: "12 lessons · 4.7 h",
    gitBadge: "6 lessons · 2.5 h",
    trainer: "Layla Haddad",
    emptyTitle: "No courses for this roadmap yet",
    errorTitle: "The courses did not load",
    retry: "Try again",
    more: "Show more courses",
    moreError: "We could not load more courses.",
  },
} as const;

const PHONE = { width: 390, height: 844 };

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test("the seeded catalogue shows six cards with size badge, roadmap pill and trainer", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/courses");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.heading);
  await expect(
    page.getByRole("banner").getByRole("navigation").first().locator("[aria-current='page']"),
  ).toHaveAttribute("href", inLanguage("/courses"));

  const cards = page.getByRole("list", { name: copy.heading }).getByRole("link");
  await expect(cards).toHaveCount(6);
  const js = cards.first();
  await expect(js).toHaveAttribute("href", inLanguage("/courses/javascript-from-scratch"));
  await expect(js).toContainText(copy.js);
  await expect(js).toContainText(copy.jsBadge);
  await expect(page.getByRole("link", { name: new RegExp(copy.jsBadge) })).toHaveAttribute(
    "href",
    inLanguage("/courses/javascript-from-scratch"),
  );
  await expect(js).toContainText(copy.web);
  await expect(js).toContainText(copy.trainer);
  await expect(cards.nth(1)).toContainText(copy.gitBadge);
  await expectNoSeriousA11yViolations(page);
});

test("the roadmap filter narrows the cards, sets ?path= and survives reload", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/courses");
  const group = page.getByRole("group", { name: copy.filter });
  await expect(group.getByRole("button", { name: copy.all })).toHaveAttribute("aria-pressed", "true");
  const cards = page.getByRole("list", { name: copy.heading }).getByRole("link");

  await group.getByRole("button", { name: copy.data }).click();
  await expect(page).toHaveURL(/path=data-analysis/);
  await expect(cards).toHaveCount(2);
  await expect(group.getByRole("button", { name: copy.data })).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  await expect(cards).toHaveCount(2);
  await expect(group.getByRole("button", { name: copy.data })).toHaveAttribute("aria-pressed", "true");

  await page.goBack();
  await expect(cards).toHaveCount(6);

  await page.goto("/courses?path=nope");
  await expect(page.getByRole("heading", { name: copy.emptyTitle })).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await group.getByRole("button", { name: copy.all }).click();
  await expect(cards).toHaveCount(6);
});

test("a phone shows one column with no horizontal scroll", async ({ page }) => {
  await page.setViewportSize(PHONE);
  await page.goto("/courses");
  const cards = page.getByRole("list").filter({ has: page.getByRole("link") }).last().getByRole("link");
  await expect(cards).toHaveCount(6);
  const first = await cards.nth(0).boundingBox();
  const second = await cards.nth(1).boundingBox();
  expect(first?.x).toBe(second?.x);
  await expectNoHorizontalScroll(page);
});

test.describe("failing API", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("error with retry, then show more with a failing second page", async ({ page, lang }) => {
    const copy = COPY[lang];
    let calls = 0;
    await page.route("**/api/courses?*", (route) => {
      calls += 1;
      if (calls <= 2)
        return route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } });
      return route.continue();
    });
    await page.goto("/courses");
    await expect(page.getByRole("heading", { name: copy.errorTitle })).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("link", { name: new RegExp(copy.js) })).toBeVisible();
    await page.unroute("**/api/courses?*");

    const real = await page.request.get("/api/courses?limit=100");
    const all = (await real.json()) as { items: unknown[]; total: number };
    let failNext = true;
    await page.route("**/api/courses?*", (route) => {
      const offset = Number(new URL(route.request().url()).searchParams.get("offset"));
      if (offset > 0 && failNext)
        return route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } });
      return route.fulfill({
        json: { items: all.items.slice(offset, offset + 1), total: all.total, limit: 1, offset },
      });
    });
    await page.goto("/courses");
    const cards = page.getByRole("list", { name: copy.heading }).getByRole("link");
    await expect(cards).toHaveCount(1);
    await page.getByRole("button", { name: copy.more }).click();
    await expect(page.getByText(copy.moreError)).toBeVisible();
    await expect(cards).toHaveCount(1);
    failNext = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(cards).toHaveCount(2);
  });

  test("an empty catalogue shows the empty state", async ({ page, lang }) => {
    await page.route("**/api/courses?*", (route) =>
      route.fulfill({ json: { items: [], total: 0, limit: 12, offset: 0 } }),
    );
    await page.goto("/courses");
    await expect(page.getByRole("heading", { name: COPY[lang].emptyTitle })).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });
});
