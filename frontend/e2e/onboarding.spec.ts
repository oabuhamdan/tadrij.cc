/** Journeys of the onboarding questions (spec feature 2, S01): real API, a fresh account per test. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, addressPrefix, test, type Language } from "./fixtures";

/** The screen's copy, from `src/features/{onboarding,auth}/strings.{en,ar}.json`. */
const COPY = {
  ar: {
    name: "الاسم",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signUp: "أنشئ حسابي",
    goal: "ماذا تريد أن تصبح أو تتعلّم؟",
    experience: "ما مستوى خبرتك الآن؟",
    depth: "إلى أي عمق تريد أن تصل؟",
    web: "تطوير الويب",
    data: "تحليل البيانات",
    notSure: "لست متأكداً بعد",
    fieldGroup: "المجال",
    fieldData: "البيانات",
    fieldSoftware: "تطوير البرمجيات",
    goalsError: "تعذّر تحميل المسارات",
    goalsRetry: "أعد المحاولة",
    beginner: "مبتدئ",
    mastery: "الإتقان",
    essentials: "الأساسيات",
    next: "التالي",
    back: "رجوع",
    skip: "تخطَّ الآن",
    step: (n: number) => `الخطوة ${n} من 3`,
    start: "ابدأ المسار",
    suggested: "مسارك المقترح",
    title: "ابدأ · تدريج",
    footnote: "يمكنك تغيير هذا في أي وقت.",
    errorTitle: "تعذّر حفظ إجاباتك",
    retry: "حاول مجدداً",
    forward: "ArrowLeft",
  },
  en: {
    name: "Name",
    email: "Email",
    password: "Password",
    signUp: "Create my account",
    goal: "What do you want to become or learn?",
    experience: "How experienced are you now?",
    depth: "How deep do you want to go?",
    web: "Web Development",
    data: "Data Analysis",
    notSure: "Not sure yet",
    fieldGroup: "Field",
    fieldData: "Data",
    fieldSoftware: "Software development",
    goalsError: "We could not load the paths",
    goalsRetry: "Try again",
    beginner: "Beginner",
    mastery: "Mastery",
    essentials: "Essentials",
    next: "Next",
    back: "Back",
    skip: "Skip for now",
    step: (n: number) => `Step ${n} of 3`,
    start: "Start path",
    suggested: "Your suggested path",
    title: "Get started · Tadrij",
    footnote: "You can change this at any time.",
    errorTitle: "We could not save your answers",
    retry: "Try again",
    forward: "ArrowRight",
  },
} as const;

/** Creates a fresh account through the sign-up page, which lands on onboarding. */
async function signUp(page: Page, lang: Language, from = "/sign-up"): Promise<void> {
  const copy = COPY[lang];
  await page.goto(from);
  await page.getByLabel(copy.name).fill("Nour");
  await page
    .getByLabel(copy.email)
    .fill(`learner-${randomUUID()}@mail.example`);
  await page.getByLabel(copy.password).fill(`pw-${randomUUID()}`);
  await page.getByRole("button", { name: copy.signUp }).click();
  await expect(page).toHaveURL(/\/onboarding/);
}

test("the three questions: Next waits for a pick, Back keeps answers, the language stays accessible", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await expect(page).toHaveTitle(copy.title);
  await expect(
    page.getByRole("heading", { level: 1, name: copy.goal }),
  ).toBeVisible();
  await expect(page.getByText(copy.step(1))).toBeVisible();
  await expect(
    page.getByRole("banner").getByRole("link", { name: "مسار" }),
  ).toHaveCount(0);
  const next = page.getByRole("button", { name: copy.next });
  await expect(next).toBeDisabled();
  const goals = (await (await page.request.get("/api/onboarding/goals")).json()) as {
    items: unknown[];
  };
  await expect(page.getByRole("radio")).toHaveCount(goals.items.length + 1);
  await expect(page.getByRole("radio", { name: copy.notSure })).toBeVisible();
  await page.getByRole("radio", { name: new RegExp(copy.data) }).click();
  await expectNoSeriousA11yViolations(page);
  await next.click();
  await expect(
    page.getByRole("heading", { level: 1, name: copy.experience }),
  ).toBeVisible();
  await expect(page.getByText(copy.step(2))).toBeVisible();
  await expect(next).toBeDisabled();
  await page.getByRole("radio", { name: new RegExp(copy.beginner) }).click();
  await next.click();
  await expect(
    page.getByRole("heading", { level: 1, name: copy.depth }),
  ).toBeVisible();
  await expect(page.getByText(copy.step(3))).toBeVisible();
  await expect(page.getByText(copy.footnote)).toBeVisible();
  await expect(page.getByRole("radio", { checked: true })).toHaveCount(0);
  await page.getByRole("button", { name: copy.back }).click();
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.beginner), checked: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: copy.back }).click();
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.data), checked: true }),
  ).toBeVisible();
  await page.getByRole("link", { name: copy.back }).click();
  await expect(page).toHaveURL(inLanguage("/"));
});

test("arrow keys select the next card in reading direction", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  const web = page.getByRole("radio", { name: new RegExp(copy.web) });
  await web.focus();
  await page.keyboard.press(copy.forward);
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.data), checked: true }),
  ).toBeFocused();
});

test("full flow saves the answers and ends on the suggestion; a revisit preselects them", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await page.getByRole("radio", { name: new RegExp(copy.data) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.beginner) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.mastery) }).click();
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.mastery) }),
  ).toContainText(/\d/);
  await page.getByRole("button", { name: copy.next }).click();
  await expect(page.getByText(copy.suggested)).toBeVisible();
  await expect(page.getByText(/^الخطوة|^Step/)).toHaveCount(0);
  await expect(page.getByRole("link", { name: copy.start })).toHaveAttribute(
    "href",
    inLanguage("/my/roadmap"),
  );
  const target = await page.request.get("/api/me/paths/data-analysis/target");
  expect(await target.json()).toEqual({ depth: "mastery" });
  await expectNoSeriousA11yViolations(page);
  await page.goto("/onboarding");
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.data), checked: true }),
  ).toBeVisible();
});

test("skipping from the first question saves Essentials and leaves no depth picked on a revisit", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await page.getByRole("button", { name: copy.skip }).click();
  await expect(page.getByText(copy.suggested)).toBeVisible();
  const target = await page.request.get("/api/me/paths/web-development/target");
  expect(await target.json()).toEqual({ depth: "essentials" });
  await page.goto("/onboarding");
  await page.getByRole("button", { name: copy.skip }).click();
  await page.getByRole("button", { name: copy.back }).click();
  await expect(page.getByRole("radio", { checked: true })).toHaveCount(0);
});

test.describe("save failure", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });
  test("a failed save shows an alert and retry works", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signUp(page, lang);
    let fail = true;
    await page.route("**/api/onboarding", async (route) => {
      if (route.request().method() === "PUT" && fail) {
        return route.fulfill({
          status: 500,
          contentType: "application/json",
          body: JSON.stringify({
            code: "internal_error",
            message: "x",
            fields: {},
          }),
        });
      }
      return route.continue();
    });
    await page.getByRole("button", { name: copy.skip }).click();
    await expect(page.getByRole("alert")).toContainText(copy.errorTitle);
    fail = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByText(copy.suggested)).toBeVisible();
  });
});

test.describe("session ended", () => {
  test.use({ expectedConsoleErrors: [/status of 401/] });
  test("a 401 on save goes to sign-in and comes back to onboarding", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signUp(page, lang);
    await page.context().clearCookies(); // the session ends while the page stays open
    await page.route("**/api/onboarding", (route) =>
      route.request().method() === "PUT"
        ? route.fulfill({
            status: 401,
            contentType: "application/json",
            body: JSON.stringify({
              code: "not_authenticated",
              message: "x",
              fields: {},
            }),
          })
        : route.continue(),
    );
    await page.getByRole("button", { name: copy.skip }).click();
    await expect(page).toHaveURL(inLanguage("/sign-in?next=%2Fonboarding"));
  });
});

test("a visitor is sent to sign-up and the phone layout does not scroll sideways", async ({
  page,
  lang,
}) => {
  await page.goto("/onboarding");
  await expect(page).toHaveURL(/\/sign-up/);
  await signUp(page, lang);
  await page.setViewportSize({ width: 390, height: 844 });
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth >
      document.documentElement.clientWidth,
  );
  expect(overflow).toBe(false);
});

test("field chips narrow the goal cards, Not sure yet stays and is saved and preselected on a revisit", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  const group = page.getByRole("group", { name: copy.fieldGroup });
  const chip = (name: string) =>
    group.getByRole("button", { name, exact: true });
  await chip(copy.fieldData).click();
  await expect(chip(copy.fieldData)).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("radio", { name: new RegExp(copy.data) })).toBeVisible();
  await expect(page.getByRole("radio", { name: new RegExp(copy.web) })).toHaveCount(0);
  await expect(page.getByRole("radio", { name: copy.notSure })).toBeVisible();
  await chip(copy.fieldSoftware).click();
  await expect(page.getByRole("radio", { name: new RegExp(copy.web) })).toBeVisible();
  await expect(page.getByRole("radio", { name: new RegExp(copy.data) })).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("radio", { name: copy.notSure }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.beginner) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.essentials) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await expect(page.getByText(copy.suggested)).toBeVisible();
  const saved = await (await page.request.get("/api/onboarding")).json();
  expect(saved.goal).toBeNull();
  await page.goto("/onboarding");
  await expect(
    page.getByRole("radio", { name: copy.notSure, checked: true }),
  ).toBeVisible();
});

test.describe("goals failing", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });
  test("the goal cards show an error with retry", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signUp(page, lang);
    let retried = false;
    await page.route("**/api/onboarding/goals*", (route) => {
      return !retried
        ? route.fulfill({
            status: 500,
            json: { code: "internal_error", message: "x", fields: {} },
          })
        : route.continue();
    });
    await page.reload();
    await expect(page.getByText(copy.goalsError)).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    retried = true;
    await page.getByRole("button", { name: copy.goalsRetry }).click();
    await expect(page.getByText(copy.goalsError)).toHaveCount(0);
    await expect(page.getByRole("radio", { name: new RegExp(copy.data) })).toBeVisible();
  });
});

/** Suggestion step (feature 3): the real map, owner and hours of the suggested path. */
const SUGGESTION_COPY = {
  ar: {
    mobile: /تطوير تطبيقات الجوال/,
    soon: "هدفك في الطريق إليك.",
    comingSoon: "قريباً",
    preview: /معاينة الخريطة/,
    curated: "من تنسيق",
    hours: (n: number) => `${n} ساعة`,
    startHere: "ابدأ من هنا",
  },
  en: {
    mobile: /Mobile App Development/,
    soon: "Your goal is on its way.",
    comingSoon: "Coming soon",
    preview: /Map preview/,
    curated: "Curated by",
    hours: (n: number) => `${n} hours`,
    startHere: "Start here",
  },
} as const;

test("the suggestion shows the real title, hours, preview and owner; Back returns to the depth question", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const extra = SUGGESTION_COPY[lang];
  await signUp(page, lang);
  await page.getByRole("radio", { name: new RegExp(copy.web) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.beginner) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.mastery) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  const map = await (
    await page.request.get("/api/paths/web-development/map")
  ).json();
  await expect(page.getByText(copy.suggested)).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 1, name: map.title[lang] }),
  ).toBeVisible();
  await expect(page.getByText(extra.hours(map.hours.mastery))).toBeVisible();
  const preview = page.getByRole("img", { name: extra.preview });
  await expect(preview).toHaveAttribute(
    "aria-label",
    new RegExp(String(map.topic_count)),
  );
  await expect(preview).toContainText(extra.startHere);
  await expect(
    page.getByText(`${extra.curated}`, { exact: false }),
  ).toContainText(map.owner.name[lang]);
  await expect(page.getByText(extra.soon)).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth,
    ),
  ).toBe(false);
  await page.getByRole("button", { name: copy.back }).click();
  await expect(
    page.getByRole("heading", { level: 1, name: copy.depth }),
  ).toBeVisible();
});

test("a goal without a live path says it is on its way and suggests the first path", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const extra = SUGGESTION_COPY[lang];
  await signUp(page, lang);
  const mobile = page.getByRole("radio", { name: extra.mobile });
  await expect(mobile).toContainText(extra.comingSoon);
  await mobile.click();
  await page.getByRole("button", { name: copy.skip }).click();
  await expect(page.getByText(extra.soon)).toBeVisible();
  await expect(page.getByRole("link", { name: copy.start })).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

/** Feature 4 (carry-route): the tried path and depth survive sign-up. */
const CARRY = {
  ar: { picker: "جرّب: إلى أين تريد أن تصل؟", data: "تحليل البيانات", mastery: "الإتقان", start: "ابدأ هذا الطريق", dataGoal: /تحليل البيانات/, masteryRe: /الإتقان/, webGoal: /تطوير الويب/ },
  en: { picker: "Try it: where do you want to get to?", data: "Data Analysis", mastery: "Mastery", start: "Start this route", dataGoal: /Data Analysis/, masteryRe: /Mastery/, webGoal: /Web Development/ },
} as const;

test("a route tried on the landing picker is preselected after sign-up and saved as the target", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const carry = CARRY[lang];
  await page.goto("/");
  const section = page.getByRole("region", { name: carry.picker });
  await section.getByRole("radio", { name: carry.data }).click();
  await section.getByRole("radio", { name: carry.mastery }).click();
  await section.getByRole("link", { name: carry.start }).click();
  await expect(page).toHaveURL(inLanguage("/sign-up?path=data-analysis&depth=mastery"));
  await page.getByLabel(copy.name).fill("Nour");
  await page.getByLabel(copy.email).fill(`learner-${randomUUID()}@mail.example`);
  await page.getByLabel(copy.password).fill(`pw-${randomUUID()}`);
  await page.getByRole("button", { name: copy.signUp }).click();
  await expect(page).toHaveURL(inLanguage("/onboarding?path=data-analysis&depth=mastery"));
  await expect(page.getByText(copy.goal)).toBeVisible();
  await expect(page.getByRole("radio", { name: carry.dataGoal, checked: true })).toBeVisible();
  await page.getByRole("button", { name: copy.next }).click();
  await page.getByRole("radio", { name: new RegExp(copy.beginner) }).click();
  await page.getByRole("button", { name: copy.next }).click();
  await expect(page.getByRole("radio", { name: carry.masteryRe, checked: true })).toBeVisible();
  await page.getByRole("button", { name: copy.next }).click();
  await expect(page.getByText(copy.suggested)).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(lang === "ar" ? "تحليل البيانات" : "Data Analysis");
  const target = await page.request.get("/api/me/paths/data-analysis/target");
  expect(await target.json()).toEqual({ depth: "mastery" });
  await expectNoSeriousA11yViolations(page);
});

test("a map's sign-up link carries its path and tried depth through sign-up", async ({ page, lang }) => {
  const copy = COPY[lang];
  const carry = CARRY[lang];
  await page.goto("/roadmaps/web-development?depth=practitioner");
  const link = page.getByRole("link", { name: lang === "ar" ? "ابدأ هذا المسار" : "Start this path" }).first();
  await expect(link).toHaveAttribute("href", new RegExp(`^${addressPrefix()}\\/sign-up\\?path=web-development&depth=practitioner&next=`));
  await link.click();
  await expect(page).toHaveURL(/path=web-development&depth=practitioner/);
  await page.getByRole("tab", { name: lang === "ar" ? "تسجيل الدخول" : "Sign in" }).click();
  await expect(page).toHaveURL(/\/sign-in\?.*path=web-development&depth=practitioner/);
  await page.getByRole("tab", { name: lang === "ar" ? "إنشاء حساب" : "Create account" }).click();
  await expect(page).toHaveURL(/\/sign-up\?.*path=web-development&depth=practitioner/);
  await page.getByLabel(copy.name).fill("Nour");
  await page.getByLabel(copy.email).fill(`learner-${randomUUID()}@mail.example`);
  await page.getByLabel(copy.password).fill(`pw-${randomUUID()}`);
  await page.getByRole("button", { name: copy.signUp }).click();
  await expect(page).toHaveURL(inLanguage("/onboarding?path=web-development&depth=practitioner"));
  await expect(page.getByRole("radio", { name: carry.webGoal, checked: true })).toBeVisible();
});

test("invalid carried values are ignored", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signUp(page, lang, "/sign-up?path=%3Cscript%3E&depth=expert");
  await expect(page).toHaveURL(inLanguage("/onboarding"));
  await expect(page.getByText(copy.goal)).toBeVisible();
  await expect(page.getByRole("radio", { checked: true })).toHaveCount(0);
});
