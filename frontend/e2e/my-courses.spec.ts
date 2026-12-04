/** Journeys of the student's page `/my/courses` (my-courses feature, screen S04) in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  addressPrefix,
  inLanguage,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    inProgress: "قيد التعلّم (2)",
    completed: "مكتملة (1)",
    finishedOn: "أنهيتها في 16 أكتوبر 2026",
    nextLesson: /^التالي: .+ \(\d+ د\)$/,
    lessonOf: (n: number) => new RegExp(`الدرس ${n} من 6`),
    continueLesson: "تابع الدرس",
    review: "راجع الدورة",
    browse: "تصفّح دورات أخرى",
    retry: "أعد المحاولة",
    emptyTitle: "لا تتابع أي دورة بعد",
    emptyCompleted: "لم تُنهِ أي دورة بعد",
    track: "تابِع هذه الدورة",
    mark: "علّم كمنتهٍ",
    name: "نور سليمان",
  },
  en: {
    signInTitle: "Sign in to open your panel",
    inProgress: "In progress (2)",
    completed: "Completed (1)",
    finishedOn: "Finished on 16 October 2026",
    nextLesson: /^Next: .+ \(\d+ min\)$/,
    lessonOf: (n: number) => new RegExp(`Lesson ${n} of 6`),
    continueLesson: "Continue lesson",
    review: "Review course",
    browse: "Browse other courses",
    retry: "Try again",
    emptyTitle: "You are not tracking any course yet",
    emptyCompleted: "You have not finished any course yet",
    track: "Track this course",
    mark: "Mark as finished",
    name: "Nour Suleiman",
  },
} as const;

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

async function csrf(page: Page): Promise<string> {
  return (
    (await (await page.request.get("/api/csrf")).json()) as { token: string }
  ).token;
}

/** Signs in through the API as the seeded demo student (read-only use). */
async function signInAsDemo(page: Page): Promise<void> {
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { email: "nour@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** A fresh account that tracks nothing. */
async function signUp(page: Page, lang: Language): Promise<void> {
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: {
      display_name: COPY[lang].name,
      email: `learner-${randomUUID()}@mail.example`,
      password: `pw-${randomUUID()}`,
    },
  });
  expect(created.status()).toBe(201);
}

test("a visitor at /my/courses is asked to sign in", async ({ page, lang }) => {
  await page.goto("/my/courses");
  await expect(
    page.getByRole("heading", { name: COPY[lang].signInTitle }),
  ).toBeVisible();
});

test("the seeded student sees both tabs, progress, links and no accessibility problems", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  await page.goto("/my/courses");
  await expect(
    page.getByRole("tab", { name: copy.inProgress }),
  ).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("tab", { name: copy.completed })).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveCount(2);
  await expect(page.getByText(copy.nextLesson)).toHaveCount(2);
  await expect(
    page.getByRole("link", { name: copy.continueLesson }),
  ).toHaveCount(2);
  const href = await page
    .getByRole("link", { name: copy.continueLesson })
    .first()
    .getAttribute("href");
  expect(href).toMatch(new RegExp(`^${addressPrefix()}\\/courses\\/[a-z0-9-]+\\?lesson=\\d+$`));
  await expect(page.getByRole("link", { name: copy.browse })).toHaveAttribute(
    "href",
    inLanguage("/courses"),
  );
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("tab", { name: copy.completed }).click();
  await expect(page).toHaveURL(/tab=completed/);
  await expect(page.getByText(copy.finishedOn)).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveAttribute(
    "aria-valuenow",
    "100",
  );
  await expect(page.getByRole("link", { name: copy.review })).toHaveAttribute(
    "href",
    inLanguage("/courses/javascript-from-scratch"),
  );
  await expectNoSeriousA11yViolations(page);

  // The tab survives a reload, and arrow keys move between tabs.
  await page.reload();
  await expect(page.getByRole("tab", { name: copy.completed })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await page.getByRole("tab", { name: copy.completed }).focus();
  await page.keyboard.press(lang === "ar" ? "ArrowRight" : "ArrowLeft");
  await expect(
    page.getByRole("tab", { name: copy.inProgress }),
  ).toHaveAttribute("aria-selected", "true");
});

test("a student with no courses sees an empty state on each tab", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  await page.goto("/my/courses");
  await expect(page.getByText(copy.emptyTitle)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await page.goto("/my/courses?tab=completed");
  await expect(page.getByText(copy.emptyCompleted)).toBeVisible();
});

test("finishing a lesson in the player moves the course on in the list", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang);
  const course = "git-and-github";
  const tracked = await page.request.put(`/api/courses/${course}/tracking`, {
    headers: { "X-CSRF-Token": await csrf(page) },
  });
  expect(tracked.ok()).toBe(true);
  await page.goto("/my/courses");
  await expect(page.getByText(copy.lessonOf(1))).toBeVisible();
  await page.getByRole("link", { name: copy.continueLesson }).click();
  await expect(page).toHaveURL(new RegExp(`/courses/${course}\\?lesson=1`));
  await page.getByRole("button", { name: copy.mark }).click();
  await page.goto("/my/courses");
  await expect(page.getByText(copy.lessonOf(2))).toBeVisible();
});

test.describe("load failure", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });
  test("a failed load shows the error state and Try again recovers", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signInAsDemo(page);
    let failing = true;
    await page.route("**/api/me/courses**", (route) =>
      failing
        ? route.fulfill({
            status: 500,
            contentType: "application/json",
            body: JSON.stringify({
              code: "server_error",
              message: "x",
              fields: {},
            }),
          })
        : route.continue(),
    );
    await page.goto("/my/courses");
    await expect(page.getByRole("alert")).toBeVisible();
    failing = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("progressbar")).toHaveCount(2);
  });
});
