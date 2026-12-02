/** Journeys of the Privacy and Terms pages (feature `legal`): footer links, draft notice, reviewed state. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    privacy: { link: "سياسة الخصوصية", url: /\/privacy$/, collected: "ما الذي نجمعه", analytics: "التحليلات (Google Analytics)", rights: "حقوقك وكيف تستعملها" },
    terms: { link: "شروط الاستخدام", url: /\/terms$/, collected: "الاستخدام المقبول", analytics: "مساهماتك", rights: "القانون الواجب التطبيق" },
    draft: "مسودة للمراجعة القانونية: لم تُعتمد بعد",
    dir: "rtl",
  },
  en: {
    privacy: { link: "Privacy Policy", url: /\/privacy$/, collected: "What we collect", analytics: "Analytics (Google Analytics)", rights: "Your rights and how to use them" },
    terms: { link: "Terms of Use", url: /\/terms$/, collected: "Acceptable use", analytics: "Your contributions", rights: "Governing law" },
    draft: "Draft for legal review: not yet approved",
    dir: "ltr",
  },
} as const;

/** Answers `/api/site` with `legal_reviewed` set, as the server does under `LEGAL_REVIEWED=true`. */
async function markReviewed(page: Page): Promise<void> {
  await page.route("**/api/site", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as Record<string, unknown>;
    await route.fulfill({ response, json: { ...body, legal_reviewed: true } });
  });
}

for (const doc of ["privacy", "terms"] as const) {
  test(`the footer opens ${doc} with the draft notice, one h1 and the sections`, async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    const text = copy[doc];
    await page.goto("/roadmaps");
    await page.getByRole("contentinfo").getByRole("link", { name: text.link }).click();
    await expect(page).toHaveURL(text.url);
    await expect(page.locator("html")).toHaveAttribute("dir", copy.dir);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(text.link);
    await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
    await expect(page.getByText(copy.draft)).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: text.collected })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: text.analytics })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: text.rights })).toBeVisible();
    await expect(page.getByRole("main").locator('a[href^="mailto:"]').first()).toHaveAttribute("dir", "ltr");
    await expectNoSeriousA11yViolations(page);
  });

  test(`the draft notice on ${doc} disappears once the texts are reviewed`, async ({ page, lang }: { page: Page; lang: Language }) => {
    await markReviewed(page);
    await page.goto(`/${doc}`);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByText(COPY[lang].draft)).toHaveCount(0);
  });
}

test("the privacy text names the cookies, the progress card and the way to ask for deletion", async ({ page, lang }: { page: Page; lang: Language }) => {
  const site = (await (await page.request.get("/api/site")).json()) as { contact_email: string };
  await page.goto("/privacy");
  const main = page.getByRole("main");
  await expect(main.getByRole("link", { name: site.contact_email }).first()).toHaveAttribute("href", `mailto:${site.contact_email}`);
  await expect(main).toContainText(lang === "ar" ? "ملف CSRF" : "The CSRF cookie");
  await expect(main).toContainText(lang === "ar" ? "بطاقة التقدّم العلنية" : "The public progress card");
});
