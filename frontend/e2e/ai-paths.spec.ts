/**
 * Journey of the admin page "AI path creation" (roadmap item 28, feature ai-setting): the switch
 * is off, turns on, survives a reload and turns off again. Runs in the `sections-*` projects
 * (one language after the other) because the switch is shared by the whole site.
 */
import type { APIRequestContext } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

const COPY = {
  en: {
    title: "AI path creation · Tadrij",
    heading: "AI path creation",
    toggle: "Allow AI path creation",
    on: "AI path creation is now on",
    off: "AI path creation is now off",
    connect: "Connect a model",
    mcp: "MCP server address",
    rest: "REST address",
    copy: "Copy the MCP server address",
    copied: "Copied",
    navItem: "AI path creation",
  },
  ar: {
    title: "إنشاء المسارات بالذكاء الاصطناعي · تدريج",
    heading: "إنشاء المسارات بالذكاء الاصطناعي",
    toggle: "السماح بإنشاء المسارات بالذكاء الاصطناعي",
    on: "أصبح إنشاء المسارات بالذكاء الاصطناعي يعمل",
    off: "أصبح إنشاء المسارات بالذكاء الاصطناعي متوقفاً",
    connect: "اربط نموذجاً",
    mcp: "عنوان خادم MCP",
    rest: "عنوان REST",
    copy: "انسخ عنوان خادم MCP",
    copied: "تم النسخ",
    navItem: "إنشاء المسارات بالذكاء الاصطناعي",
  },
} satisfies Record<Language, Record<string, string>>;

async function signInAdmin(request: APIRequestContext): Promise<void> {
  const csrf = (await (await request.get("/api/csrf")).json()) as { token: string };
  const response = await request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email: "muna@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

test("admin turns AI path creation on and off and sees the addresses", async ({ page, lang, context }) => {
  const copy = COPY[lang];
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await signInAdmin(page.request);
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1, name: copy.heading })).toBeVisible();
  await expect(page.getByRole("complementary").getByRole("link", { name: copy.navItem })).toHaveAttribute("aria-current", "page");

  const toggle = page.getByRole("switch", { name: copy.toggle });
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  await expectNoSeriousA11yViolations(page);

  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "true");
  await expect(page.getByText(copy.on)).toBeAttached();

  await page.reload();
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute("aria-checked", "true");

  await expect(page.getByRole("heading", { level: 2, name: copy.connect })).toBeVisible();
  await expect(page.getByRole("textbox", { name: copy.mcp })).toHaveValue(/\/api\/mcp$/);
  await expect(page.getByRole("textbox", { name: copy.mcp })).toHaveAttribute("dir", "ltr");
  await expect(page.getByRole("textbox", { name: copy.rest })).toHaveValue(/\/api\/ai$/);
  await page.getByRole("button", { name: copy.copy }).click();
  await expect(page.getByText(copy.copied)).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("switch", { name: copy.toggle }).click();
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute("aria-checked", "false");
  await expect(page.getByText(copy.off)).toBeAttached();
});

test("the page fits a phone with no sideways scroll", async ({ page }) => {
  await signInAdmin(page.request);
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(page.getByRole("switch")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
});
