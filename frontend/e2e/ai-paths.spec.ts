/**
 * Journey of the admin page "AI path creation" (roadmap item 28, feature ai-setting): the switch
 * is off, turns on, survives a reload and turns off again. Runs in the `sections-*` projects
 * (one language after the other) because the switch is shared by the whole site.
 */
import type { APIRequestContext } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

// The switch is shared by the whole site, so the journeys must not interleave.
test.describe.configure({ mode: "serial" });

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

const TOKEN_COPY = {
  en: {
    toggle: "Allow AI path creation",
    newToken: "New token",
    label: "Label",
    submit: "Create token",
    secretTitle: "Copy your token now",
    secret: "Token",
    copy: "Copy",
    done: "I have copied it",
    copied: "Token copied",
    empty: "No tokens yet",
    revoke: "Revoke the token e2e token",
    confirm: "Revoke token",
    revoked: "Revoked",
    revokedToast: "Token e2e token revoked",
    offHint: "Turn on AI path creation above to issue tokens.",
    labelRequired: "Give the token a label.",
  },
  ar: {
    toggle: "السماح بإنشاء المسارات بالذكاء الاصطناعي",
    newToken: "رمز جديد",
    label: "التسمية",
    submit: "إنشاء الرمز",
    secretTitle: "انسخ رمزك الآن",
    secret: "الرمز",
    copy: "نسخ",
    done: "نسخته",
    copied: "تم نسخ الرمز",
    empty: "لا رموز بعد",
    revoke: "إلغاء الرمز e2e token",
    confirm: "إلغاء الرمز",
    revoked: "ملغى",
    revokedToast: "أُلغي الرمز e2e token",
    offHint: "شغّل إنشاء المسارات بالذكاء الاصطناعي أعلاه لإصدار الرموز.",
    labelRequired: "اكتب تسمية للرمز.",
  },
} satisfies Record<Language, Record<string, string>>;

test("admin issues a token, uses it once, revokes it", async ({ page, lang, context, playwright, baseURL }) => {
  const copy = TOKEN_COPY[lang];
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await signInAdmin(page.request);
  await page.goto(inLanguage("/admin/ai-paths"));

  const toggle = page.getByRole("switch", { name: copy.toggle });
  await expect(toggle).toBeVisible();
  if ((await toggle.getAttribute("aria-checked")) === "true") await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  await expect(page.getByRole("button", { name: copy.newToken })).toBeDisabled();
  await expect(page.getByText(copy.offHint)).toBeVisible();
  await toggle.click();
  await expect(page.getByRole("button", { name: copy.newToken })).toBeEnabled();
  await expect(page.getByText(copy.empty)).toBeVisible();

  await page.getByRole("button", { name: copy.newToken }).click();
  await page.getByRole("button", { name: copy.submit }).click();
  await expect(page.getByText(copy.labelRequired)).toBeVisible();
  await page.getByRole("textbox", { name: copy.label }).fill("e2e token");
  await page.getByRole("button", { name: copy.submit }).click();

  const dialog = page.getByRole("dialog", { name: copy.secretTitle });
  await expect(dialog).toBeVisible();
  const field = dialog.getByRole("textbox", { name: copy.secret });
  await expect(field).toHaveAttribute("dir", "ltr");
  await expect(field).toHaveAttribute("readonly", "");
  const secret = await field.inputValue();
  expect(secret.length).toBeGreaterThan(20);
  await dialog.getByRole("button", { name: copy.copy, exact: true }).click();
  await expect(page.getByText(copy.copied)).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(secret);
  await expectNoSeriousA11yViolations(page);
  await dialog.getByRole("button", { name: copy.done }).click();
  await expect(dialog).toBeHidden();

  await page.reload();
  await expect(page.getByText("e2e token")).toBeVisible();
  await expect(page.locator("body")).not.toContainText(secret);
  await expectNoSeriousA11yViolations(page);

  const model = await playwright.request.newContext({ baseURL, extraHTTPHeaders: { Authorization: `Bearer ${secret}` } });
  expect((await model.get("/api/ai/fields")).status()).toBe(200);

  await page.getByRole("button", { name: copy.revoke }).click();
  await page.getByRole("dialog").getByRole("button", { name: copy.confirm }).click();
  await expect(page.getByText(copy.revokedToast)).toBeVisible();
  await expect(page.getByText(copy.revoked, { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: copy.revoke })).toHaveCount(0);
  expect((await model.get("/api/ai/fields")).status()).toBe(401);
  await model.dispose();

  await page.getByRole("switch", { name: copy.toggle }).click();
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute("aria-checked", "false");
});

test("the token block fits a phone with no sideways scroll", async ({ page }) => {
  await signInAdmin(page.request);
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(page.getByRole("button", { name: TOKEN_COPY.en.newToken }).or(page.getByRole("button", { name: TOKEN_COPY.ar.newToken }))).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
});
