/** Journeys of the sign-in tab and sign out (spec feature 2 `sign-in`, P12): real API, fresh accounts. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

/** The screen's copy in each language, from `src/features/auth/strings.*.json` and `src/app/strings.*.json`. */
const COPY = {
  ar: {
    signInLink: "تسجيل الدخول",
    title: "تسجيل الدخول · مسار",
    tabSignIn: "تسجيل الدخول",
    heading: "أهلاً بعودتك",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    submit: "ادخل",
    busy: "جارٍ تسجيل الدخول…",
    hint: "المدرّبون ومالكو المسارات والإدارة يدخلون من هنا أيضاً، وتظهر لوحاتهم في قائمة الحساب.",
    invalid: "البريد الإلكتروني أو كلمة المرور غير صحيحة.",
    emailMissing: "اكتب بريدك الإلكتروني.",
    passwordMissing: "اكتب كلمة المرور.",
    rateLimited: "محاولات كثيرة. انتظر دقيقة ثم حاول مجدداً.",
    generic: "حدث خطأ ما. حاول مجدداً.",
    forgot: "نسيت كلمة المرور؟",
    forgotNoEmail: "راسلنا من صفحة تواصل معنا بالبريد الذي سجّلت به وسيساعدك الفريق على الدخول.",
    contactLink: "تواصل معنا",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    myPanel: "لوحتي",
    account: "قائمة الحساب",
    signOut: "تسجيل الخروج",
    signOutFailed: "تعذّر تسجيل الخروج. حاول مجدداً.",
    menu: "القائمة",
    name: "نور سليمان",
  },
  en: {
    signInLink: "Sign in",
    title: "Sign in · Masar",
    tabSignIn: "Sign in",
    heading: "Welcome back",
    email: "Email",
    password: "Password",
    submit: "Sign in",
    busy: "Signing in…",
    hint: "Trainers, path owners and staff sign in here too; their panels appear in the account menu.",
    invalid: "Email or password is incorrect.",
    emailMissing: "Enter your email.",
    passwordMissing: "Enter a password.",
    rateLimited: "Too many attempts. Wait a minute and try again.",
    generic: "Something went wrong. Try again.",
    forgot: "Forgot your password?",
    forgotNoEmail: "Write to us through Contact Us from the address you signed up with and the team will help you back in.",
    contactLink: "Contact Us",
    signInTitle: "Sign in to open your panel",
    myPanel: "My panel",
    account: "Account menu",
    signOut: "Sign out",
    signOutFailed: "Could not sign out. Try again.",
    menu: "Menu",
    name: "Nour Suleiman",
  },
} as const;

/** The live session page's buttons, from `src/features/live/strings.*.json`. */
const REGISTER = {
  ar: { register: "سجّل", cancel: "إلغاء التسجيل" },
  en: { register: "Register", cancel: "Cancel registration" },
} as const;

const PHONE = { width: 390, height: 844 };

interface Account {
  email: string;
  password: string;
}

/** A new account made through the API (a password made at run time), then signed out again. */
async function createAccount(page: Page, lang: Language): Promise<Account> {
  const account = { email: `learner-${randomUUID()}@mail.example`, password: `pw-${randomUUID()}` };
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { display_name: COPY[lang].name, email: account.email, password: account.password },
  });
  expect(created.status()).toBe(201);
  await page.context().clearCookies();
  return account;
}

async function fillSignIn(page: Page, lang: Language, account: Account): Promise<void> {
  await page.getByLabel(COPY[lang].email).fill(account.email);
  await page.getByLabel(COPY[lang].password).fill(account.password);
}

function submitButton(page: Page, lang: Language) {
  return page.getByRole("main").getByRole("button", { name: COPY[lang].submit, exact: true });
}

test("signing in from the navbar shows a busy button, lands on the dashboard, and the page then sends you on", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const account = await createAccount(page, lang);
  let release = (): void => undefined;
  const held = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/auth/sign-in", async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("/");
  await page.getByRole("banner").getByRole("link", { name: copy.signInLink }).click();
  await expect(page).toHaveURL(inLanguage("/sign-in"));
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("tab", { name: copy.tabSignIn })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("heading", { level: 1, name: copy.heading })).toBeVisible();
  await expect(page.getByText(copy.hint)).toBeVisible();
  const email = page.getByLabel(copy.email);
  await expect(email).toHaveAttribute("autocomplete", "username");
  await expect(email).toHaveAttribute("dir", "ltr");
  await expect(page.getByLabel(copy.password)).toHaveAttribute("autocomplete", "current-password");
  await expectNoSeriousA11yViolations(page);

  await fillSignIn(page, lang, { ...account, email: account.email.toUpperCase() });
  await submitButton(page, lang).click();
  const busy = page.getByRole("button", { name: copy.busy });
  await expect(busy).toBeDisabled();
  await expect(busy).toHaveAttribute("aria-busy", "true");
  release();

  await expect(page).toHaveURL(inLanguage("/dashboard"));
  // The dashboard is in the student panel, whose header has no "My panel" link: the panel's side menu marks it.
  await expect(page.getByRole("complementary").locator("[aria-current='page']")).toHaveAttribute("href", inLanguage("/dashboard"));
  await expect(page.getByRole("banner").getByRole("button", { name: copy.account })).toBeVisible();
  await page.goto("/sign-in");
  await expect(page).toHaveURL(inLanguage("/dashboard"));
});

test("an empty submit shows both field errors and focuses the email", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await submitButton(page, lang).click();
  const email = page.getByLabel(copy.email);
  await expect(email).toBeFocused();
  await expect(email).toHaveAccessibleDescription(copy.emailMissing);
  await expect(page.getByLabel(copy.password)).toHaveAccessibleDescription(copy.passwordMissing);
  await expectNoSeriousA11yViolations(page);
});

test.describe("a wrong password", () => {
  test.use({ expectedConsoleErrors: [/status of 401/] });

  test("shows the one generic alert, clears the password and focuses the email", async ({ page, lang }) => {
    const copy = COPY[lang];
    const account = await createAccount(page, lang);
    await page.goto("/sign-in");
    await fillSignIn(page, lang, { ...account, password: `${account.password}-wrong` });
    await submitButton(page, lang).click();
    await expect(page.getByRole("alert")).toHaveText(copy.invalid);
    await expect(page.getByLabel(copy.password)).toHaveValue("");
    await expect(page.getByLabel(copy.email)).toBeFocused();
    await expect(page).toHaveURL(inLanguage("/sign-in"));
    await expectNoSeriousA11yViolations(page);

    await fillSignIn(page, lang, { email: `nobody-${randomUUID()}@mail.example`, password: account.password });
    await submitButton(page, lang).click();
    await expect(page.getByLabel(copy.password)).toHaveValue("");
    await expect(page.getByRole("alert")).toHaveText(copy.invalid);
  });
});

test("a panel's Sign in comes back to the panel; an unsafe next goes to the dashboard", async ({ page, lang }) => {
  const copy = COPY[lang];
  const account = await createAccount(page, lang);
  await page.goto("/design-system/panel/student?tab=1");
  await expect(page.getByRole("heading", { level: 1, name: copy.signInTitle })).toBeVisible();
  await page.getByRole("main").getByRole("link", { name: copy.signInLink, exact: true }).click();
  await expect(page).toHaveURL(inLanguage("/sign-in?next=%2Fdesign-system%2Fpanel%2Fstudent%3Ftab%3D1"));
  await fillSignIn(page, lang, account);
  await submitButton(page, lang).click();
  await expect(page).toHaveURL(inLanguage("/design-system/panel/student?tab=1"));
  await expect(page.getByRole("complementary")).toBeVisible();

  await page.context().clearCookies();
  await page.goto("/sign-in?next=//evil.example");
  await fillSignIn(page, lang, account);
  await submitButton(page, lang).click();
  await expect(page).toHaveURL(inLanguage("/dashboard"));
});

test("signing out from the avatar menu (keyboard) lands on Home as a visitor, also after a reload", async ({ page, lang }) => {
  const copy = COPY[lang];
  const account = await createAccount(page, lang);
  await page.goto("/sign-in");
  await fillSignIn(page, lang, account);
  await submitButton(page, lang).click();
  await expect(page).toHaveURL(inLanguage("/dashboard"));

  const banner = page.getByRole("banner");
  await banner.getByRole("button", { name: copy.account }).click();
  const signOut = page.getByRole("menu").getByRole("menuitem", { name: copy.signOut });
  await page.keyboard.press("End");
  await expect(signOut).toBeFocused();
  await expectNoSeriousA11yViolations(page);
  await page.keyboard.press("Enter");

  await expect(page).toHaveURL(inLanguage("/"));
  await expect(banner.getByRole("link", { name: copy.signInLink })).toBeVisible();
  await expect(banner.getByRole("button", { name: copy.account })).toHaveCount(0);
  // The session is gone on the server too: a reload is still a visitor.
  await page.reload();
  await expect(banner.getByRole("link", { name: copy.signInLink })).toBeVisible();
});

test("writes keep working after sign-in, and after signing out and in as someone else, with no reload (SEC-02)", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const first = await createAccount(page, lang);
  const second = await createAccount(page, lang);
  const register = page.getByRole("button", { name: REGISTER[lang].register, exact: true });
  const cancel = page.getByRole("button", { name: REGISTER[lang].cancel });
  const banner = page.getByRole("banner");

  async function signInThroughForm(account: Account): Promise<void> {
    await page.getByLabel(copy.email).fill(account.email);
    await page.getByLabel(copy.password).fill(account.password);
    await submitButton(page, lang).click();
    await expect(page).toHaveURL(inLanguage("/dashboard"));
  }

  /** Opens the session by in-app links only (no page load), registers, then cancels so nothing is left behind. */
  async function registerAndCancel(): Promise<void> {
    await page.locator(`a[href="${inLanguage("/live")}"]`).first().click();
    await page.locator(`a[href="${inLanguage("/live/js-qa")}"]`).first().click();
    await expect(page).toHaveURL(/\/live\/js-qa$/);
    await register.click();
    await expect(cancel).toBeVisible();
    await cancel.click();
    await expect(register).toBeVisible();
  }

  await page.goto("/sign-in");
  await signInThroughForm(first);
  await registerAndCancel();

  await banner.getByRole("button", { name: copy.account }).click();
  await page.getByRole("menu").getByRole("menuitem", { name: copy.signOut }).click();
  await expect(page).toHaveURL(inLanguage("/"));
  await banner.getByRole("link", { name: copy.signInLink }).click();
  await signInThroughForm(second);
  await registerAndCancel();
});

test.describe("a failing sign out", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("keeps the person signed in and says so in a toast", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.route("**/api/viewer", (route) =>
      route.fulfill({ json: { viewer: { display_name: copy.name, panels: ["student"] } } }),
    );
    await page.route("**/api/auth/sign-out", (route) =>
      route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } }),
    );
    await page.goto("/roadmaps");
    await page.getByRole("banner").getByRole("button", { name: copy.account }).click();
    await page.getByRole("menuitem", { name: copy.signOut }).click();
    await expect(page.getByText(copy.signOutFailed)).toBeVisible();
    await expect(page).toHaveURL(inLanguage("/roadmaps"));
    await expect(page.getByRole("banner").getByRole("button", { name: copy.account })).toBeVisible();
  });
});

test("Forgot your password? reveals how to get back in through the contact email", async ({ page, lang }) => {
  const copy = COPY[lang];
  const site = (await (await page.request.get("/api/site")).json()) as { contact_email: string };
  await page.goto("/sign-in");
  const forgot = page.getByRole("button", { name: copy.forgot });
  await expect(forgot).toHaveAttribute("aria-expanded", "false");
  await expect(page.getByRole("main").getByRole("link", { name: site.contact_email })).toHaveCount(0);
  await forgot.click();
  await expect(forgot).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByRole("main").locator(`a[href="mailto:${site.contact_email}"]`)).toHaveText(site.contact_email);
  await expectNoSeriousA11yViolations(page);
  await forgot.click();
  await expect(forgot).toHaveAttribute("aria-expanded", "false");
});

test.describe("without the site info", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("the forgot note points to Contact Us", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.route("**/api/site", (route) =>
      route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } }),
    );
    await page.goto("/sign-in");
    await page.getByRole("button", { name: copy.forgot }).click();
    await expect(page.getByText(copy.forgotNoEmail)).toBeVisible();
    await page.getByRole("main").getByRole("link", { name: copy.contactLink }).click();
    await expect(page).toHaveURL(inLanguage("/contact"));
  });
});

test.describe("a throttled or failing server", () => {
  test.use({ expectedConsoleErrors: [/status of (429|500)/] });

  test("shows the throttling alert, then the generic one", async ({ page, lang }) => {
    const copy = COPY[lang];
    let status = 429;
    await page.route("**/api/auth/sign-in", (route) =>
      route.fulfill({
        status,
        json: { code: status === 429 ? "rate_limited" : "internal_error", message: "x", fields: {} },
      }),
    );
    await page.goto("/sign-in");
    await fillSignIn(page, lang, { email: "someone@mail.example", password: "whatever-it-is" });
    await submitButton(page, lang).click();
    await expect(page.getByRole("alert")).toHaveText(copy.rateLimited);
    status = 500;
    await submitButton(page, lang).click();
    await expect(page.getByRole("alert")).toHaveText(copy.generic);
    await expect(page).toHaveURL(inLanguage("/sign-in"));
  });
});

test.describe("phone", () => {
  test.use({ viewport: PHONE });

  test("signing out from the phone menu lands on Home as a visitor", async ({ page, lang }) => {
    const copy = COPY[lang];
    const account = await createAccount(page, lang);
    await page.goto("/sign-in");
    await fillSignIn(page, lang, account);
    await submitButton(page, lang).click();
    await expect(page).toHaveURL(inLanguage("/dashboard"));

    await page.getByRole("button", { name: copy.menu }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByRole("link", { name: copy.signInLink })).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
    await dialog.getByRole("button", { name: copy.signOut }).click();
    await expect(page).toHaveURL(inLanguage("/"));
    await page.getByRole("button", { name: copy.menu }).click();
    await expect(page.getByRole("dialog").getByRole("link", { name: copy.signInLink })).toBeVisible();
  });
});
