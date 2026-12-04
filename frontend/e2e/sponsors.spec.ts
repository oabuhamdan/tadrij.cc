/** Journeys of the Sponsors page (feature `sponsors`): the footer link, the copy and the way to write to us. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    header: "ادعمنا", band: "ساهم في إبقاء التعلّم متاحاً للجميع", cta: "كن راعياً", link: "الرعاة", motto: /كن واحداً منهم/, reasons: "إلى أين يذهب دعمك؟", note: "ما المجاني وما قد يتغيّر", wall: "رعاتنا", join: "كن راعياً", dir: "rtl" },
  en: { header: "Sponsor us", band: "Help keep learning open", cta: "Become a sponsor", link: "Sponsors", motto: /Be that someone/, reasons: "Where your support goes", note: "What is free, and what may change", wall: "Our sponsors", join: "Become a sponsor", dir: "ltr" },
} as const;

test("the footer opens the sponsors page with one h1, the motto and its sections", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps");
  await page.getByRole("contentinfo").getByRole("link", { name: copy.link }).click();
  await expect(page).toHaveURL(/\/sponsors$/);
  await expect(page.locator("html")).toHaveAttribute("dir", copy.dir);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.link);
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  await expect(page.getByText(copy.motto)).toBeVisible();
  for (const name of [copy.reasons, copy.note, copy.wall, copy.join]) {
    await expect(page.getByRole("heading", { level: 2, name })).toBeVisible();
  }
  await expectNoSeriousA11yViolations(page);
});

test("the sponsors page shows the contact address as a left-to-right mail link", async ({ page }: { page: Page }) => {
  const site = (await (await page.request.get("/api/site")).json()) as { contact_email: string };
  await page.goto("/sponsors");
  const mail = page.getByRole("main").locator('a[href^="mailto:"]');
  await expect(mail).toHaveAttribute("href", `mailto:${site.contact_email}`);
  await expect(mail).toHaveAttribute("dir", "ltr");
});

test("the header and the Home page both invite people to sponsor", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 2, name: copy.band })).toBeVisible();
  await page.getByRole("banner").getByRole("link", { name: copy.header }).click();
  await expect(page).toHaveURL(/\/sponsors$/);
  await page.goto("/");
  await page.getByRole("region", { name: copy.band }).getByRole("link", { name: copy.cta }).click();
  await expect(page).toHaveURL(/\/sponsors$/);
});
