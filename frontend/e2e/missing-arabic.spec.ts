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
  const row = page.getByRole("list", { name: copy.pathTitle }).getByRole("listitem").filter({ hasText: copy.resource });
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
