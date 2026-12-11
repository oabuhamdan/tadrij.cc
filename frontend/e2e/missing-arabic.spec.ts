/** Journeys of the Missing in Arabic page (feature `missing-arabic`): the list, the footer link and the badge on a resource card. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    title: "غير متوفر بالعربية",
    pathTitle: "تطوير الويب",
    resource: "JavaScript في ساعتين",
    source: /افتح المصدر الإنجليزي/,
    badge: "بالإنجليزية فقط",
    badgeName: /بالإنجليزية فقط/,
    help: "كيف تساعد",
    write: "راسلنا",
    dir: "rtl",
    byTopic: "الموضوع",
    byPath: "المسار",
    topicTitle: "JavaScript",
    pathSection: "غير متوفر بالعربية في هذا المسار",
  },
  en: {
    title: "Missing in Arabic",
    pathTitle: "Web Development",
    resource: "JavaScript in two hours",
    source: /Open the English source/,
    badge: "English only",
    badgeName: /English only/,
    help: "How to help",
    write: "Write to us",
    dir: "ltr",
    byTopic: "By topic",
    byPath: "By path",
    topicTitle: "JavaScript",
    pathSection: "Missing in Arabic in this path",
  },
} as const;

test("the page lists the English-only resources grouped by path, with the way to help", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto(inLanguage("/missing-arabic"));
  await expect(page.locator("html")).toHaveAttribute("dir", copy.dir);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  await expect(page).toHaveTitle(new RegExp(copy.title));
  await expect(page.getByText(copy.help)).toBeVisible();
  await expect(page.getByRole("link", { name: copy.write })).toBeVisible();
  await expect(page.locator("p[role=status]")).toContainText(/\d/);
  const group = page.getByRole("heading", { level: 2, name: copy.pathTitle });
  await expect(group).toBeVisible();
  const row = page.getByRole("listitem").filter({ hasText: copy.resource }).last();
  await expect(row.getByRole("link", { name: copy.source })).toHaveAttribute("href", /^https:\/\//);
  await expectNoSeriousA11yViolations(page);
});

test("the footer opens the page", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto(inLanguage("/roadmaps"));
  await page.getByRole("contentinfo").getByRole("link", { name: copy.title }).click();
  await expect(page).toHaveURL(/\/missing-arabic$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.title);
});

test("an English-only resource card carries a badge that opens the page", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto(inLanguage("/roadmaps/web-development/javascript?level=essentials"));
  const card = page.getByRole("listitem").filter({ hasText: copy.resource });
  const badge = card.getByRole("link", { name: copy.badgeName });
  await expect(badge).toHaveText(copy.badge);
  await badge.click();
  await expect(page).toHaveURL(/\/missing-arabic$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.title);
});

test("the list says so when the answer is empty", async ({ page, lang }: { page: Page; lang: Language }) => {
  await page.route("**/api/missing-arabic*", (route) =>
    route.fulfill({ json: { items: [], total: 0, limit: 50, offset: 0 } }),
  );
  await page.goto(inLanguage("/missing-arabic"));
  await expect(page.getByRole("heading", { level: 2, name: lang === "ar" ? "لا شيء ناقص الآن" : "Nothing is missing right now" })).toBeVisible();
});

test("the list can be shown by path, by topic or both", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto(inLanguage("/missing-arabic"));
  const views = page.getByRole("group", { name: lang === "ar" ? "تجميع حسب" : "Group by" });
  await expect(views.getByRole("button", { pressed: true })).toHaveCount(1);
  await expect(page.getByRole("heading", { level: 3 }).first()).toBeVisible();
  await views.getByRole("button", { name: copy.byPath, exact: true }).click();
  await expect(page.getByRole("heading", { level: 3 })).toHaveCount(0);
  await expect(page.getByRole("heading", { level: 2, name: copy.pathTitle })).toBeVisible();
  await views.getByRole("button", { name: copy.byTopic, exact: true }).click();
  await expect(page).toHaveURL(/view=topic/);
  await expect(page.getByRole("heading", { level: 2, name: copy.topicTitle })).toBeVisible();
  await expect(page.getByRole("heading", { level: 2, name: copy.pathTitle })).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
});

test("a path page lists its own English-only resources and links to the full page", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto(inLanguage("/roadmaps/web-development"));
  const section = page.getByRole("region", { name: copy.pathSection });
  await expect(section.getByText(copy.resource, { exact: true })).toBeVisible();
  await section.getByRole("link", { name: lang === "ar" ? "عرض كل المصادر بالإنجليزية فقط" : "See all English-only resources" }).click();
  await expect(page).toHaveURL(/\/missing-arabic$/);
});

test("switching the section off removes the menu link, the footer link and the path list", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.route("**/api/site/sections", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as { items: { key: string; visible: boolean }[]; nav: string[] };
    await route.fulfill({
      status: response.status(),
      json: {
        items: body.items.map((item) => (item.key === "missing-arabic" ? { ...item, visible: false } : item)),
        nav: body.nav.filter((key) => key !== "missing-arabic"),
      },
    });
  });
  await page.goto(inLanguage("/roadmaps/web-development"));
  await expect(page.getByRole("link", { name: copy.title })).toHaveCount(0);
  await expect(page.getByRole("region", { name: copy.pathSection })).toHaveCount(0);
  await page.goto(inLanguage("/missing-arabic"));
  await expect(page.getByRole("heading", { level: 1, name: copy.title })).toHaveCount(0);
});

test("the menu links to the page while the section is on", async ({ page, lang }: { page: Page; lang: Language }) => {
  await page.goto(inLanguage("/"));
  await page.getByRole("banner").getByRole("link", { name: COPY[lang].title }).click();
  await expect(page).toHaveURL(/\/missing-arabic$/);
});
