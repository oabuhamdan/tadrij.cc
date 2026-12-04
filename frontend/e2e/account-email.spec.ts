/**
 * Journeys of the account-email pages (ADR 0016): forgot password, reset and verify with bad
 * tokens, the unverified notice after sign-up, and the Google button. Token-success flows are
 * covered by the backend tests (`tests/test_account_email.py`): the API exposes no test mailbox.
 */
import { randomUUID } from "node:crypto";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    forgotTitle: "إعادة تعيين كلمة المرور",
    email: "البريد الإلكتروني",
    send: "أرسل رابط إعادة التعيين",
    sent: "إذا كان لهذا البريد حساب فرابط إعادة التعيين في الطريق إليه.",
    resetTitle: "اختر كلمة مرور جديدة",
    newPassword: "كلمة المرور الجديدة",
    save: "احفظ كلمة المرور الجديدة",
    resetInvalid: "رابط إعادة التعيين غير صالح أو انتهت صلاحيته.",
    verifyInvalid: "الرابط غير صالح أو انتهت صلاحيته.",
    notice: "أكّد بريدك الإلكتروني: أرسلنا لك رابطاً عند التسجيل.",
    resend: "إعادة الإرسال",
    resent: "رابط جديد في الطريق إليك.",
    name: "الاسم",
    password: "كلمة المرور",
    create: "أنشئ حسابي",
    google: "المتابعة عبر Google",
    skip: "تخطَّ الآن",
  },
  en: {
    forgotTitle: "Reset your password",
    email: "Email",
    send: "Send reset link",
    sent: "If that address has an account, a reset link is on its way.",
    resetTitle: "Choose a new password",
    newPassword: "New password",
    save: "Save new password",
    resetInvalid: "This reset link is invalid or has expired.",
    verifyInvalid: "This link is invalid or has expired.",
    notice: "Confirm your email: we sent you a link when you signed up.",
    resend: "Resend",
    resent: "A new link is on its way.",
    name: "Name",
    password: "Password",
    create: "Create my account",
    google: "Continue with Google",
    skip: "Skip for now",
  },
} as const satisfies Record<Language, Record<string, string>>;

test("forgot password answers the same generic confirmation for any address", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/forgot-password");
  await expect(page.getByRole("heading", { level: 1, name: copy.forgotTitle })).toBeVisible();
  await page.getByLabel(copy.email).fill(`nobody-${randomUUID()}@mail.example`);
  await page.getByRole("button", { name: copy.send }).click();
  await expect(page.getByText(copy.sent)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test.describe("a bad token", () => {
  test.use({ expectedConsoleErrors: [/status of 400/] });

  test("reset-password with a bad token shows the invalid state", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/reset-password?token=not-a-real-token");
    await expect(page.getByRole("heading", { level: 1, name: copy.resetTitle })).toBeVisible();
    await page.getByLabel(copy.newPassword).fill(`pw-${randomUUID()}`);
    await page.getByRole("button", { name: copy.save }).click();
    await expect(page.getByText(copy.resetInvalid)).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });

  test("verify-email with a bad token shows the invalid state", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/verify-email?token=not-a-real-token");
    await expect(page.getByText(copy.verifyInvalid)).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });
});

test("a new account sees the unverified notice and can resend", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/sign-up");
  await page.getByLabel(copy.name).fill("Learner");
  await page.getByLabel(copy.email).fill(`learner-${randomUUID()}@mail.example`);
  await page.getByLabel(copy.password).fill(`pw-${randomUUID()}`);
  await page.getByRole("button", { name: copy.create }).click();
  // Onboarding has its own frame; the notice shows on the site pages after it.
  await page.getByRole("button", { name: copy.skip }).click();
  await page.goto("/roadmaps");
  const notice = page.getByText(copy.notice);
  await expect(notice).toBeVisible();
  await page.getByRole("button", { name: copy.resend }).click();
  await expect(page.getByText(copy.resent)).toBeVisible();
});

test("the Google button is hidden while the site has it off and links to the API start when on", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await expect(page.getByRole("tab", { name: lang === "ar" ? "تسجيل الدخول" : "Sign in" })).toBeVisible();
  await expect(page.getByRole("link", { name: copy.google })).toHaveCount(0);

  await page.route("**/api/site", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as Record<string, unknown>;
    await route.fulfill({ response, json: { ...body, google_sign_in: true } });
  });
  await page.goto("/sign-in?next=/courses");
  await expect(page.getByRole("link", { name: copy.google })).toHaveAttribute(
    "href",
    "/api/auth/google/start?next=%2Fcourses",
  );
});
