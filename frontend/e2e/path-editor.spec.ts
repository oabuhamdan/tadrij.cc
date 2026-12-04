/** Journeys of the Path editor page frame (path-editor feature editor-shell) in Arabic and English, as the seeded path owners Layla and Sara. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    ready: "جاهزية",
    publish: "انشر التغييرات",
    toast: "نُشرت التغييرات، ويراها الطلاب الآن",
    unpublished: "تغييرات غير منشورة",
    published: "منشور",
    content: "المواضيع والمحتوى",
    links: "روابط المسار",
    linksTitle: "روابط المسار",
    tablist: "أقسام المحرّر",
    title: "تطوير الويب",
    publishedPathTitle: "تحليل البيانات",
  },
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    ready: "Ready",
    publish: "Publish changes",
    toast: "Changes published, students see them now",
    unpublished: "Unpublished changes",
    published: "Published",
    content: "Topics and content",
    links: "Path links",
    linksTitle: "Path links",
    tablist: "Editor sections",
    title: "Web Development",
    publishedPathTitle: "Data Analysis",
  },
} as const;

async function signIn(page: Page, lang: Language, email: string): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page.getByLabel(copy.password).fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page.getByRole("main").getByRole("button", { name: copy.signIn, exact: true }).click();
  await expect(page).not.toHaveURL(/sign-in/);
}

test("a visitor and a student see the panel guard, not the editor", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/owner/editor");
  await expect(page.getByRole("heading", { name: copy.signInTitle })).toBeVisible();
  await signIn(page, lang, "nour@tadrij.example");
  await page.goto("/owner/editor");
  await expect(page.getByRole("heading", { name: copy.noAccessTitle })).toBeVisible();
  await expect(page.getByRole("tablist")).toHaveCount(0);
});

// Publishes Sara's path: roadmap-map.spec asserts the review date of web-development, which a publish would change.
test("the owner sees the real numbers, switches tabs and publishes", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signIn(page, lang, "sara@tadrij.example");
  await page.goto("/owner/editor");
  await expect(page.getByRole("heading", { level: 1, name: copy.publishedPathTitle })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("dir", lang === "ar" ? "rtl" : "ltr");

  const header = page.getByRole("region", { name: copy.publishedPathTitle });
  const stats = header.getByRole("list");
  const chip = header.getByRole("status");
  // topic-map.spec adds and deletes a topic on this path in parallel: re-read the API with every attempt
  // so the exact numbers and chip are always compared against the same moment.
  await expect(async () => {
    await page.goto("/owner/editor");
    const overview = await (await page.request.get("/api/owner/paths/data-analysis/editor")).json();
    await expect(header.getByRole("img", { name: new RegExp(String(overview.readiness_percent)) })).toBeVisible({ timeout: 1000 });
    for (const value of Object.values(overview.stats) as number[]) {
      await expect(stats.getByText(String(value), { exact: true }).first()).toBeVisible({ timeout: 1000 });
    }
    // The Arabic and English runs share one database: only the first sees unpublished changes.
    await expect(chip).toContainText(overview.has_unpublished_changes ? copy.unpublished : copy.published, { timeout: 1000 });
  }).toPass({ timeout: 15_000 });
  await header.getByRole("button", { name: copy.publish }).click();
  await expect(page.getByRole("status").filter({ hasText: copy.toast })).toBeVisible();
  await expect(chip).toContainText(copy.published);
  await expect(chip).not.toContainText(copy.unpublished);

  await expect(page.getByRole("tablist", { name: copy.tablist })).toBeVisible();
  await expect(page.getByRole("tab", { name: new RegExp(copy.content) })).toHaveAttribute("aria-selected", "true");
  await page.getByRole("tab", { name: new RegExp(copy.links) }).click();
  await expect(page).toHaveURL(/tab=links/);
  await expect(page.getByRole("heading", { level: 2, name: copy.linksTitle })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.goto("/owner/editor?tab=links");
  await expect(page.getByRole("tab", { name: new RegExp(copy.links) })).toHaveAttribute("aria-selected", "true");
});

test("the editor fits a phone without sideways page scroll", async ({ page, lang }) => {
  await signIn(page, lang, "layla@tadrij.example");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/owner/editor");
  await expect(page.getByRole("heading", { level: 1, name: COPY[lang].title })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
