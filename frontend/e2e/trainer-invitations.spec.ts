/** Journeys of trainer invitations (admin-users feature 3): the A02 dialog and the `/invite/<token>` page, Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    open: "+ ادعُ مدرّباً",
    title: "ادعُ مدرّباً",
    email: "البريد الإلكتروني",
    profile: "اربطه بملف مدرّب",
    noProfile: "بلا ملف بعد",
    send: "أرسل الدعوة",
    sent: (email: string) => `أُرسلت الدعوة إلى ${email}`,
    invalid: "الصيغة غير صحيحة.",
    missing: "هذا الحقل مطلوب.",
    alreadyTrainer: "هذا الشخص مدرّب بالفعل.",
    profilesError: "تعذّر تحميل الملفات. ما زال بإمكانك الدعوة بالبريد.",
    retry: "أعد المحاولة",
    visitorTitle: "أنت مدعوّ للتدريس في مسار",
    signIn: "سجّل الدخول",
    signUp: "أنشئ حساباً",
    signedInTitle: "أنت مدعوّ لتصبح مدرّباً في مسار",
    accept: "اقبل الدعوة",
    successTitle: "أصبحت الآن مدرّباً",
    ownerNote: "تظهر لوحة المالك عندما يُسنَد إليك مسار.",
    notFoundTitle: "هذه الدعوة غير متاحة",
    expiredTitle: "انتهت صلاحية هذه الدعوة",
    wrongTitle: "هذه الدعوة لحساب آخر",
    signOut: "تسجيل الخروج",
  },
  en: {
    open: "+ Invite a trainer",
    title: "Invite a trainer",
    email: "Email address",
    profile: "Link to a trainer profile",
    noProfile: "No profile yet",
    send: "Send invitation",
    sent: (email: string) => `Invitation sent to ${email}`,
    invalid: "This format is not valid.",
    missing: "This field is required.",
    alreadyTrainer: "This person is already a trainer.",
    profilesError: "The profiles did not load. You can still invite by email.",
    retry: "Try again",
    visitorTitle: "You are invited to teach on Tadrij",
    signIn: "Sign in",
    signUp: "Sign up",
    signedInTitle: "You are invited to become a trainer on Tadrij",
    accept: "Accept the invitation",
    successTitle: "You are now a trainer",
    ownerNote: "The owner panel appears once a path is assigned to you.",
    notFoundTitle: "This invitation is not available",
    expiredTitle: "This invitation has expired",
    wrongTitle: "This invitation is for a different account",
    signOut: "Sign out",
  },
} as const;

const TOKEN = process.env.DEMO_INVITATION_TOKEN ?? "dev-demo-invitation-token-0123456789abcdef";
const PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test.describe("the invite dialog, as the seeded admin", () => {
  test.beforeEach(async ({ page }) => {
    await signInAs(page, "muna@tadrij.example");
  });

  test("checks the email without a request, sends, toasts, and returns focus", async ({ page, lang }) => {
    const copy = COPY[lang];
    const posts: string[] = [];
    page.on("request", (request) => {
      if (request.method() === "POST" && request.url().includes("/api/admin/trainer-invitations")) posts.push(request.url());
    });
    await page.goto("/admin/users");
    const opener = page.getByRole("button", { name: copy.open });
    await opener.click();
    const dialog = page.getByRole("dialog", { name: copy.title });
    const email = dialog.getByLabel(copy.email);
    await expect(email).toHaveAttribute("dir", "ltr");
    await expect(dialog.getByLabel(copy.profile)).toContainText(copy.noProfile);
    await expectNoSeriousA11yViolations(page);

    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(email).toHaveAccessibleDescription(new RegExp(copy.missing));
    await email.fill("not-an-email");
    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(email).toHaveAccessibleDescription(new RegExp(copy.invalid));
    expect(posts).toHaveLength(0);

    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(opener).toBeFocused();

    await opener.click();
    await email.fill("new.trainer@tadrij.example");
    const request = page.waitForRequest((r) => r.method() === "POST" && r.url().includes("/api/admin/trainer-invitations"));
    await dialog.getByRole("button", { name: copy.send }).click();
    expect((await request).postDataJSON()).toEqual({ email: "new.trainer@tadrij.example", trainer_slug: null });
    await expect(dialog).toBeHidden();
    await expect(page.getByText(copy.sent("new.trainer@tadrij.example"))).toBeVisible();
  });

  test.describe("server refusal", () => {
    test.use({ expectedConsoleErrors: [/status of 409/] });
    test("an existing trainer is refused inline and the dialog stays open", async ({ page, lang }) => {
      const copy = COPY[lang];
      await page.goto("/admin/users");
      await page.getByRole("button", { name: copy.open }).click();
      const dialog = page.getByRole("dialog", { name: copy.title });
      await dialog.getByLabel(copy.email).fill("sara@tadrij.example");
      await dialog.getByRole("button", { name: copy.send }).click();
      await expect(dialog.getByRole("alert")).toHaveText(copy.alreadyTrainer);
      await expect(dialog.getByRole("button", { name: copy.send })).toBeEnabled();
    });
  });

  test.describe("profile options failing", () => {
    test.use({ expectedConsoleErrors: [/status of 500/] });
    test("the select is disabled with a retry and inviting by email still works", async ({ page, lang }) => {
      const copy = COPY[lang];
      let fail = true;
      await page.route("**/api/admin/trainer-profiles*", (route) =>
        fail ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } }) : route.continue(),
      );
      await page.goto("/admin/users");
      await page.getByRole("button", { name: copy.open }).click();
      const dialog = page.getByRole("dialog", { name: copy.title });
      await expect(dialog.getByText(copy.profilesError)).toBeVisible();
      await expect(dialog.getByLabel(copy.profile)).toBeDisabled();
      await expect(dialog.getByLabel(copy.email)).toBeEnabled();
      fail = false;
      await dialog.getByRole("button", { name: copy.retry, exact: true }).click();
      await expect(dialog.getByLabel(copy.profile)).toBeEnabled();
    });
  });

  test("fits a phone without sideways scroll", async ({ page, lang }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/admin/users");
    await page.getByRole("button", { name: COPY[lang].open }).click();
    await expectNoHorizontalScroll(page);
  });
});

test.describe("the invitation page", () => {
  test("a visitor is offered sign in and sign up with the way back, and no referrer is sent", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto(`/invite/${TOKEN}`);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.visitorTitle);
    const next = `?next=${encodeURIComponent(`/invite/${TOKEN}`)}`;
    await expect(page.getByRole("main").getByRole("link", { name: copy.signIn })).toHaveAttribute("href", inLanguage(`/sign-in${next}`));
    await expect(page.getByRole("main").getByRole("link", { name: copy.signUp })).toHaveAttribute("href", inLanguage(`/sign-up${next}`));
    await expect(page.locator("meta[name=referrer]")).toHaveAttribute("content", "no-referrer");
    await expectNoSeriousA11yViolations(page);
    await expectNoHorizontalScroll(page);
  });

  test.describe("refusals", () => {
    test.use({ expectedConsoleErrors: [/status of (403|404|410)/] });

    test("a different account sees the wrong-account state with Sign out", async ({ page, lang }) => {
      const copy = COPY[lang];
      await signInAs(page, "nour@tadrij.example");
      await page.goto(`/invite/${TOKEN}`);
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.signedInTitle);
      await page.getByRole("button", { name: copy.accept }).click();
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.wrongTitle);
      await expectNoSeriousA11yViolations(page);
      await page.getByRole("main").getByRole("button", { name: copy.signOut }).click();
      await expect(page).toHaveURL(inLanguage("/"));
    });

    test("an unknown token and an expired one have their own states", async ({ page, lang }) => {
      const copy = COPY[lang];
      await signInAs(page, "nour@tadrij.example");
      await page.goto("/invite/unknown-token-0123456789abcdef0123");
      await page.getByRole("button", { name: copy.accept }).click();
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.notFoundTitle);
      await expectNoSeriousA11yViolations(page);

      await page.route("**/api/trainer-invitations/accept", (route) =>
        route.fulfill({ status: 410, json: { code: "invitation_expired", message: "x", fields: {} } }),
      );
      await page.goto(`/invite/${TOKEN}`);
      await page.getByRole("button", { name: copy.accept }).click();
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.expiredTitle);
      await expectNoSeriousA11yViolations(page);
    });
  });

  test("the invited person signs up, lands back on the link, accepts once, and the token is then spent", async ({ page, lang }) => {
    // The seeded token works once per e2e database, so only one language project spends it.
    test.skip(lang !== "en", "the seeded invitation is single use");
    const copy = COPY.en;
    await page.goto(`/invite/${TOKEN}`);
    await page.getByRole("main").getByRole("link", { name: copy.signUp }).click();
    await page.getByLabel("Name").fill("Invited Person");
    await page.getByLabel("Email").fill("invitee@tadrij.example");
    await page.getByLabel("Password").fill("a-long-test-password-1");
    await page.getByRole("button", { name: "Create my account" }).click();
    // Sign-up returns to the invitation because `next` is an /invite path.
    await expect(page).toHaveURL(inLanguage(`/invite/${TOKEN}`));
    const accepting = page.waitForRequest((r) => r.url().includes("/api/trainer-invitations/accept"));
    await page.getByRole("button", { name: copy.accept }).click();
    expect((await accepting).postDataJSON()).toEqual({ token: TOKEN });
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.successTitle);
    await expect(page.getByText(copy.ownerNote)).toBeVisible();
    await expect(page.getByRole("main").getByRole("link")).toHaveCount(2);
    await expectNoSeriousA11yViolations(page);
  });
});
