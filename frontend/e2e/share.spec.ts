/** Journeys of the Share menu on a path and a trainer and of the owner share kit (feature share-previews) in Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: { share: "مشاركة", copy: "نسخ الرابط", copied: "تم النسخ", channels: ["واتساب", "إكس", "لينكدإن"], kit: "شارك مسارك", download: "تنزيل الصورة" },
  en: { share: "Share", copy: "Copy link", copied: "Copied", channels: ["WhatsApp", "X", "LinkedIn"], kit: "Share your path", download: "Download image" },
} as const;

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function publicBase(page: Page): Promise<string> {
  const site = (await (await page.request.get("/api/site")).json()) as { public_base_url: string };
  return site.public_base_url.replace(/\/+$/, "");
}

/** Opens the Share menu with the keyboard and checks the four items. */
async function openMenu(page: Page, lang: Language): Promise<void> {
  const copy = COPY[lang];
  const button = page.getByRole("button", { name: new RegExp(copy.share) });
  await button.focus();
  await page.keyboard.press("Enter");
  const menu = page.getByRole("menu");
  await expect(menu).toBeVisible();
  await expect(menu.getByRole("menuitem", { name: copy.copy })).toBeFocused();
  for (const name of copy.channels) {
    await expect(menu.getByRole("menuitem", { name: new RegExp(name) })).toHaveAttribute("rel", "noopener noreferrer");
  }
}

for (const [label, address, home] of [
  ["a path", "/roadmaps/web-development", "web-development"],
  ["a trainer", "/trainers/layla-haddad", "layla-haddad"],
] as const) {
  test(`the Share menu on ${label} copies the tagged link and lists three channels`, async ({ page, context, lang }: { page: Page; context: import("@playwright/test").BrowserContext; lang: Language }) => {
    const copy = COPY[lang];
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.goto(address);
    const base = await publicBase(page);
    await openMenu(page, lang);
    const menu = page.getByRole("menu");
    await expect(menu.getByRole("menuitem", { name: new RegExp(copy.channels[0]) })).toHaveAttribute("href", /^https:\/\/wa\.me\/\?text=/);
    await expect(menu.getByRole("menuitem", { name: new RegExp(copy.channels[1]) })).toHaveAttribute("href", /^https:\/\/twitter\.com\/intent\/tweet\?url=/);
    await expect(menu.getByRole("menuitem", { name: new RegExp(copy.channels[2]) })).toHaveAttribute("href", /^https:\/\/www\.linkedin\.com\/sharing\/share-offsite\/\?url=/);
    await expectNoSeriousA11yViolations(page);

    await page.keyboard.press("ArrowDown");
    await expect(menu.getByRole("menuitem", { name: new RegExp(copy.channels[0]) })).toBeFocused();
    await page.keyboard.press("ArrowUp");
    await page.keyboard.press("Enter");
    await expect(page.getByRole("status").filter({ hasText: copy.copied })).toBeVisible();
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    expect(copied).toBe(`${base}${inLanguage(address)}?utm_source=copy&utm_medium=share`);
    expect(copied).toContain(home);

    await page.keyboard.press("Escape");
    await expect(menu).toHaveCount(0);
    await expect(page.getByRole("button", { name: new RegExp(copy.share) })).toBeFocused();
  });
}

test("the Share menu stays inside a phone viewport on the path header", async ({ page, lang }: { page: Page; lang: Language }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/roadmaps/web-development");
  await openMenu(page, lang);
  const box = await page.getByRole("menu").locator("xpath=..").boundingBox();
  if (box === null) throw new Error("the menu has no box");
  expect(box.x).toBeGreaterThanOrEqual(0);
  expect(box.x + box.width).toBeLessThanOrEqual(390);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  for (const name of [COPY[lang].copy, ...COPY[lang].channels]) {
    await expect(page.getByRole("menu").getByRole("menuitem", { name: new RegExp(name) })).toBeInViewport({ ratio: 1 });
  }
});

test("a blocked clipboard offers the link in a read-only field", async ({ page, lang }: { page: Page; lang: Language }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", { value: { writeText: () => Promise.reject(new Error("blocked")) } });
  });
  await page.goto("/trainers/layla-haddad");
  await openMenu(page, lang);
  await page.getByRole("menuitem", { name: COPY[lang].copy }).click();
  const field = page.getByRole("textbox");
  await expect(field).toHaveAttribute("readonly", "");
  await expect(field).toHaveValue(/utm_source=copy&utm_medium=share/);
});

test("the owner share kit shows both links, the image and the post text", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "layla@tadrij.example");
  await page.goto("/owner");
  await expect(page.getByRole("heading", { name: copy.kit })).toBeVisible();
  const base = await publicBase(page);
  const links = page.locator("section[aria-label] input");
  await expect(links).toHaveCount(2);
  await expect(links.first()).toHaveValue(`${base}/roadmaps/web-development?utm_source=copy&utm_medium=share`);
  await expect(links.last()).toHaveValue(`${base}/en/roadmaps/web-development?utm_source=copy&utm_medium=share`);
  await expect(page.locator("section[aria-label] textarea").last()).toHaveValue(/\/en\/roadmaps\/web-development\?utm_source=copy/);
  await expect(page.locator("img[src^='/api/seo/og/path/web-development.png?lang=']")).toHaveCount(2);
  await expect(page.getByRole("link", { name: new RegExp(copy.download) }).first()).toHaveAttribute("download", /web-development/);
  await expectNoSeriousA11yViolations(page);
});
