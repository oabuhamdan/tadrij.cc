/** Journeys of the sign-up tab (spec feature 1 `sign-up`, P12): real API, fresh accounts. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

/** The screen's copy in each language, from `src/features/auth/strings.{en,ar}.json`. */
const COPY = {
  ar: {
    signUpLink: "أنشئ حساباً",
    title: "إنشاء حساب · تدريج",
    crumb: "الدخول والتسجيل",
    tabs: "الدخول أو التسجيل",
    tabSignUp: "إنشاء حساب",
    tabSignIn: "تسجيل الدخول",
    heading: "ابدأ مسارك مجاناً",
    name: "الاسم",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    passwordHint: "8 أحرف على الأقل.",
    submit: "أنشئ حسابي",
    busy: "جارٍ إنشاء حسابك…",
    nameMissing: "اكتب اسمك.",
    emailMissing: "اكتب بريدك الإلكتروني.",
    passwordMissing: "اكتب كلمة المرور.",
    passwordTooShort: "استخدم 8 أحرف على الأقل.",
    exists: "يوجد حساب بهذا البريد الإلكتروني.",
    signInInstead: "سجّل الدخول بدلاً من ذلك",
    rateLimited: "محاولات كثيرة. انتظر دقيقة ثم حاول مجدداً.",
    generic: "حدث خطأ ما. حاول مجدداً.",
    asideTitle: "ماذا يضيف لك الحساب؟",
    keepBrowsing: "تابع التصفّح دون حساب",
    myPanel: "لوحتي",
    account: "قائمة الحساب",
    onboardingHeading: "ماذا تريد أن تصبح أو تتعلّم؟",
    displayName: "نور سليمان",
    initial: "ن",
    forwardKey: "ArrowLeft",
  },
  en: {
    signUpLink: "Sign up",
    title: "Create account · Tadrij",
    crumb: "Sign in and sign up",
    tabs: "Sign in or sign up",
    tabSignUp: "Create account",
    tabSignIn: "Sign in",
    heading: "Start your path for free",
    name: "Name",
    email: "Email",
    password: "Password",
    passwordHint: "At least 8 characters.",
    submit: "Create my account",
    busy: "Creating your account…",
    nameMissing: "Enter your name.",
    emailMissing: "Enter your email.",
    passwordMissing: "Enter a password.",
    passwordTooShort: "Use at least 8 characters.",
    exists: "An account with this email already exists.",
    signInInstead: "Sign in instead",
    rateLimited: "Too many attempts. Wait a minute and try again.",
    generic: "Something went wrong. Try again.",
    asideTitle: "What does an account add?",
    keepBrowsing: "Keep browsing without an account",
    myPanel: "My panel",
    onboardingHeading: "What do you want to become or learn?",
    account: "Account menu",
    displayName: "Nour Suleiman",
    initial: "N",
    forwardKey: "ArrowRight",
  },
} as const;

const PHONE = { width: 390, height: 844 };

/** A new address per test (the e2e database lives for the whole run). */
function freshEmail(): string {
  return `learner-${randomUUID()}@mail.example`;
}

/** A password made at run time; journeys never hold a seeded account's password. */
function freshPassword(): string {
  return `pw-${randomUUID()}`;
}

async function fillSignUp(page: Page, lang: Language, email: string): Promise<void> {
  const copy = COPY[lang];
  await page.getByLabel(copy.name).fill(copy.displayName);
  await page.getByLabel(copy.email).fill(email);
  await page.getByLabel(copy.password).fill(freshPassword());
}

test("the navbar's Sign up opens the sign-up tab with its form and aside", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/");
  await page.getByRole("banner").getByRole("link", { name: copy.signUpLink }).click();
  await expect(page).toHaveURL(inLanguage("/sign-up"));
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("navigation", { name: lang === "ar" ? "مسار التنقّل" : "Breadcrumb" })).toContainText(copy.crumb);
  const tablist = page.getByRole("tablist", { name: copy.tabs });
  await expect(tablist.getByRole("tab")).toHaveText([copy.tabSignUp, copy.tabSignIn]);
  await expect(tablist.getByRole("tab", { name: copy.tabSignUp })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("tabpanel", { name: copy.tabSignUp })).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: copy.heading })).toBeVisible();
  const email = page.getByLabel(copy.email);
  await expect(email).toHaveAttribute("dir", "ltr");
  await expect(email).toHaveAttribute("placeholder", "name@example.com");
  await expect(email).toHaveCSS("text-align", lang === "ar" ? "end" : "start");
  await expect(page.getByLabel(copy.password)).toHaveAccessibleDescription(copy.passwordHint);
  await expect(page.getByRole("heading", { level: 2, name: copy.asideTitle })).toBeVisible();
  await expect(page.getByRole("main").getByRole("listitem")).toHaveCount(4);
  await expect(page.getByText("Google")).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
});

test("the tabs sit in design order for the reading direction and follow the keyboard and the mouse", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/sign-up?next=/courses");
  const signUpTab = page.getByRole("tab", { name: copy.tabSignUp });
  const signInTab = page.getByRole("tab", { name: copy.tabSignIn });
  const upBox = await signUpTab.boundingBox();
  const inBox = await signInTab.boundingBox();
  if (!upBox || !inBox) throw new Error("both tabs must be laid out");
  // Create account is at the inline start: the right in Arabic, the left in English.
  if (lang === "ar") expect(upBox.x).toBeGreaterThan(inBox.x);
  else expect(upBox.x).toBeLessThan(inBox.x);
  await expect(signUpTab).toHaveAttribute("tabindex", "0");
  await expect(signInTab).toHaveAttribute("tabindex", "-1");

  await signUpTab.focus();
  await page.keyboard.press(copy.forwardKey);
  await expect(page).toHaveURL(inLanguage("/sign-in?next=%2Fcourses"));

  await page.goto("/sign-up");
  await page.getByRole("tab", { name: copy.tabSignUp }).focus();
  await page.keyboard.press("End");
  await expect(page).toHaveURL(inLanguage("/sign-in"));

  await page.goto("/sign-up");
  await page.getByRole("tab", { name: copy.tabSignIn }).click();
  await expect(page).toHaveURL(inLanguage("/sign-in"));
});

test("an empty submit shows the three field errors and focuses the name", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/sign-up");
  await page.getByRole("button", { name: copy.submit }).click();
  const name = page.getByLabel(copy.name);
  await expect(name).toBeFocused();
  await expect(name).toHaveAttribute("aria-invalid", "true");
  await expect(name).toHaveAccessibleDescription(copy.nameMissing);
  await expect(page.getByLabel(copy.email)).toHaveAccessibleDescription(copy.emailMissing);
  await expect(page.getByLabel(copy.password)).toHaveAccessibleDescription(`${copy.passwordMissing} ${copy.passwordHint}`);
  await expect(page).toHaveURL(inLanguage("/sign-up"));
  await expectNoSeriousA11yViolations(page);
});

test("a short password is refused before sending and focus goes to it", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/sign-up");
  await page.getByLabel(copy.name).fill(copy.displayName);
  await page.getByLabel(copy.email).fill(freshEmail());
  await page.getByLabel(copy.password).fill("1234567");
  await page.getByLabel(copy.password).press("Enter");
  const password = page.getByLabel(copy.password);
  await expect(password).toBeFocused();
  await expect(password).toHaveAccessibleDescription(`${copy.passwordTooShort} ${copy.passwordHint}`);
  await expect(page.getByLabel(copy.name)).not.toHaveAttribute("aria-invalid", "true");
});

test("signing up shows a busy button, then lands on onboarding signed in", async ({ page, lang }) => {
  const copy = COPY[lang];
  let release = (): void => undefined;
  const held = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/auth/sign-up", async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("/sign-up");
  await fillSignUp(page, lang, freshEmail());
  await page.getByRole("button", { name: copy.submit }).click();
  const busy = page.getByRole("button", { name: copy.busy });
  await expect(busy).toBeDisabled();
  await expect(busy).toHaveAttribute("aria-busy", "true");
  release();

  await expect(page).toHaveURL(inLanguage("/onboarding"));
  await expect(page.getByRole("heading", { level: 1, name: copy.onboardingHeading })).toBeVisible();

  // The session is a cookie: a reload still knows the person, and the auth page sends them on.
  await page.goto("/sign-up");
  await expect(page).toHaveURL(inLanguage("/dashboard"));
  const banner = page.getByRole("banner");
  // The dashboard is in the student panel, whose header has no "My panel" link: its side menu marks the page.
  await expect(page.getByRole("complementary").locator("[aria-current='page']")).toHaveAttribute("href", inLanguage("/dashboard"));
  await expect(banner.getByRole("button", { name: copy.account })).toHaveText(copy.initial);
  await expect(banner.getByRole("link", { name: copy.signUpLink })).toHaveCount(0);
});

test.describe("an email that already has an account", () => {
  test.use({ expectedConsoleErrors: [/status of 409/] });

  test("is refused in any case with an alert offering Sign in instead", async ({ page, lang }) => {
    const copy = COPY[lang];
    const email = freshEmail();
    await page.goto("/sign-up");
    await fillSignUp(page, lang, email);
    await page.getByRole("button", { name: copy.submit }).click();
    await expect(page).toHaveURL(inLanguage("/onboarding"));
    await page.context().clearCookies();

    await page.goto("/sign-up?next=/courses");
    await fillSignUp(page, lang, `  ${email.toUpperCase()} `);
    await page.getByRole("button", { name: copy.submit }).click();
    const alert = page.getByRole("alert");
    await expect(alert).toContainText(copy.exists);
    await expect(page).toHaveURL(inLanguage("/sign-up?next=/courses"));
    await expectNoSeriousA11yViolations(page);
    await alert.getByRole("link", { name: copy.signInInstead }).click();
    await expect(page).toHaveURL(inLanguage("/sign-in?next=%2Fcourses"));
  });
});

test.describe("a failing server", () => {
  test.use({ expectedConsoleErrors: [/status of (429|500)/] });

  test("shows the throttling alert, then the generic one", async ({ page, lang }) => {
    const copy = COPY[lang];
    let status = 429;
    await page.route("**/api/auth/sign-up", (route) =>
      route.fulfill({
        status,
        json: { code: status === 429 ? "rate_limited" : "internal_error", message: "x", fields: {} },
      }),
    );
    await page.goto("/sign-up");
    await fillSignUp(page, lang, freshEmail());
    await page.getByRole("button", { name: copy.submit }).click();
    await expect(page.getByRole("alert")).toHaveText(copy.rateLimited);
    status = 500;
    await page.getByRole("button", { name: copy.submit }).click();
    await expect(page.getByRole("alert")).toHaveText(copy.generic);
    await expect(page).toHaveURL(inLanguage("/sign-up"));
  });
});

test("Keep browsing without an account goes to the roadmaps", async ({ page, lang }) => {
  await page.goto("/sign-up");
  await page.getByRole("link", { name: COPY[lang].keepBrowsing }).click();
  await expect(page).toHaveURL(inLanguage("/roadmaps"));
});

test.describe("signed in", () => {
  test("opening sign-up goes to a safe next or the dashboard", async ({ page }) => {
    await page.route("**/api/viewer", (route) =>
      route.fulfill({ json: { viewer: { display_name: "Nour", panels: ["student"] } } }),
    );
    // The viewer is faked, so the panel's own requests have no session behind them: answer them too.
    await page.route("**/api/me/dashboard", (route) =>
      route.fulfill({ json: {
          deeper: null,
          focus: null,
          next_session: null,
          paths: [],
          weekly: { goal_hours: 6, saved: false, learned_minutes: 0, ends_at: "2026-10-24T21:00:00Z" },
        },
      }),
    );
    await page.route("**/api/me/badges", (route) => route.fulfill({ json: { live: 0 } }));
    await page.goto("/sign-up");
    await expect(page).toHaveURL(inLanguage("/dashboard"));
    await page.goto("/sign-up?next=/courses");
    await expect(page).toHaveURL(inLanguage("/courses"));
    await page.goto("/sign-up?next=//evil.example");
    await expect(page).toHaveURL(inLanguage("/dashboard"));
  });
});

test.describe("phone", () => {
  test.use({ viewport: PHONE });

  test("the form and the aside stack in one column without sideways scrolling", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/sign-up");
    const form = page.getByRole("tabpanel", { name: copy.tabSignUp });
    const aside = page.getByRole("complementary");
    await expect(form).toBeVisible();
    const formBox = await form.boundingBox();
    const asideBox = await aside.boundingBox();
    if (!formBox || !asideBox) throw new Error("form and aside must be laid out");
    expect(asideBox.y).toBeGreaterThan(formBox.y + formBox.height);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBe(0);
    await expectNoSeriousA11yViolations(page);
  });
});
