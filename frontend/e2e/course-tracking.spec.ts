/** Journeys of tracking a course (courses feature 3, screen P05) in Arabic and English, against the real API. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  inLanguage,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    track: "تابِع هذه الدورة",
    hint: "يمكنك المشاهدة الآن. التسجيل يحفظ الدروس التي أنهيتها.",
    tracking: "تتابع هذه الدورة",
    myCourses: "اذهب إلى دوراتي",
    progress: (done: number) => `${done} من 12 درساً منتهياً`,
    allFinished: "أنهيت كل الدروس",
    mark: "علّم كمنتهٍ",
    undo: "منتهٍ، تراجع",
    finished: "منتهٍ",
    lessonOf: (n: number) => `الدرس ${n} من 12`,
    trackError: "تعذّر بدء متابعة هذه الدورة. حاول مرة أخرى.",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    submit: "ادخل",
    name: "نور سليمان",
  },
  en: {
    track: "Track this course",
    hint: "You can watch now. Signing up saves the lessons you finished.",
    tracking: "Tracking this course",
    myCourses: "Go to my courses",
    progress: (done: number) => `${done} of 12 lessons finished`,
    allFinished: "All lessons finished",
    mark: "Mark as finished",
    undo: "Finished, undo",
    finished: "finished",
    lessonOf: (n: number) => `Lesson ${n} of 12`,
    trackError: "We could not start tracking this course. Please try again.",
    email: "Email",
    password: "Password",
    submit: "Sign in",
    name: "Nour Suleiman",
  },
} as const;

const SLUG = "/courses/javascript-from-scratch";
const API = "/api/courses/javascript-from-scratch";

interface Account {
  email: string;
  password: string;
}

/** A new account made through the API; sign-up leaves it signed in. */
async function signUp(page: Page, lang: Language): Promise<Account> {
  const account = {
    email: `learner-${randomUUID()}@mail.example`,
    password: `pw-${randomUUID()}`,
  };
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": csrf.token },
    data: {
      display_name: COPY[lang].name,
      email: account.email,
      password: account.password,
    },
  });
  expect(created.status()).toBe(201);
  return account;
}

function lessonButtons(page: Page) {
  return page
    .getByRole("list")
    .filter({ has: page.getByRole("button", { name: /8:20/ }) })
    .getByRole("button");
}

test("a visitor is sent to sign in and back to the same lesson, with no progress request", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const account = await signUp(page, lang);
  await page.context().clearCookies();
  const trackingCalls: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/tracking")) trackingCalls.push(request.url());
  });
  await page.goto(`${SLUG}?lesson=3`);
  await expect(page.getByText(copy.hint)).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
  expect(trackingCalls).toEqual([]);
  await page.getByRole("link", { name: copy.track }).click();
  await page.getByLabel(copy.email).fill(account.email);
  await page.getByLabel(copy.password).fill(account.password);
  await page
    .getByRole("main")
    .getByRole("button", { name: copy.submit, exact: true })
    .click();
  await expect(page).toHaveURL(inLanguage(`${SLUG}?lesson=3`));
  await expect(page.getByText(copy.lessonOf(3))).toBeVisible();
  await expect(page.getByRole("button", { name: copy.track })).toBeVisible();
});

test("a student tracks the course, finishes lessons, and the progress survives a reload and undo", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await page.goto(SLUG);
  await expect(page.getByRole("button", { name: copy.track })).toBeVisible();
  await expect(page.getByRole("button", { name: copy.mark })).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("button", { name: copy.track }).click();
  await expect(page.getByText(copy.tracking)).toBeVisible();
  await expect(
    page.getByRole("link", { name: copy.myCourses }),
  ).toHaveAttribute("href", inLanguage("/my/courses"));
  const bar = page.getByRole("progressbar");
  await expect(bar).toHaveAccessibleName(/JavaScript/);
  await expect(page.getByText(copy.progress(0))).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("button", { name: copy.mark }).click();
  await expect(page.getByRole("button", { name: copy.undo })).toBeVisible();
  await expect(page.getByText(copy.progress(1))).toBeVisible();
  await expect(lessonButtons(page).first()).toContainText(copy.finished);

  await page.reload();
  await expect(page.getByText(copy.progress(1))).toBeVisible();
  // The lesson shown was pinned into the address, so finishing it did not move the page on.
  await expect(page.getByText(copy.lessonOf(1))).toBeVisible();
  await expect(page.getByRole("button", { name: copy.undo })).toBeVisible();

  // A fresh open without ?lesson= lands on the first unfinished lesson.
  await page.goto(SLUG);
  await expect(page.getByText(copy.lessonOf(2))).toBeVisible();
  await expect(page).toHaveURL(inLanguage(`${SLUG}?lesson=2`));

  await page.goto(`${SLUG}?lesson=1`);
  await page.getByRole("button", { name: copy.undo }).click();
  await expect(page.getByText(copy.progress(0))).toBeVisible();
  await expect(page.getByRole("button", { name: copy.mark })).toBeVisible();
});

test("finishing every lesson fills the bar, and a second student sees none of it", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await page.goto(SLUG);
  await page.getByRole("button", { name: copy.track }).click();
  await expect(page.getByText(copy.progress(0))).toBeVisible();
  for (let n = 1; n <= 12; n += 1) {
    await page.getByRole("button", { name: copy.mark }).click();
    await expect(page.getByText(copy.progress(n))).toBeVisible();
    if (n < 12) await expect(page.getByText(copy.lessonOf(n))).toBeVisible();
    if (n < 12) await lessonButtons(page).nth(n).click();
  }
  await expect(page.getByText(copy.allFinished)).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveAttribute(
    "aria-valuenow",
    "12",
  );
  await expectNoSeriousA11yViolations(page);

  await page.context().clearCookies();
  await signUp(page, lang);
  await page.goto(SLUG);
  await expect(page.getByRole("button", { name: copy.track })).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveCount(0);
  await expect(page.getByText(copy.lessonOf(1))).toBeVisible();
});

test.describe("failing track call", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("shows an inline error and keeps the button usable", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signUp(page, lang);
    await page.route(`**${API}/tracking`, (route) =>
      route.request().method() === "PUT"
        ? route.fulfill({
            status: 500,
            json: { code: "internal_error", message: "x", fields: {} },
          })
        : route.continue(),
    );
    await page.goto(SLUG);
    await page.getByRole("button", { name: copy.track }).click();
    await expect(page.getByText(copy.trackError)).toBeVisible();
    await expect(page.getByRole("button", { name: copy.track })).toBeEnabled();
  });
});

test("on a phone the tracked card and lessons fit with no horizontal scroll", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(SLUG);
  await page.getByRole("button", { name: copy.track }).click();
  await expect(page.getByText(copy.progress(0))).toBeVisible();
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});
