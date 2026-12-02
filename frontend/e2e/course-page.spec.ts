/** Journeys of the public course page (courses feature 2, screen P05) in Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    title: "JavaScript من الصفر · مسار",
    lessonOf: (n: number) => `الدرس ${n} من 12`,
    lesson1: "ما هي JavaScript؟",
    lesson5: "الدوال",
    about: "عن الدورة",
    chip: /تطوير الويب ›.*·.*الأساسيات/,
    trainer: "ليلى حدّاد",
    owner: "مالك مسار تطوير الويب",
    size: "12 درساً · 4.7 س · مجانية",
    track: "تابِع هذه الدورة",
    lessons: "الدروس",
    play: /شغّل/,
    back: "الدورات",
    notFound: "لم نجد هذه الدورة",
    seeAll: "عرض كل الدورات",
    errorTitle: "تعذّر تحميل الدورة",
    retry: "أعد المحاولة",
    unavailable: "فيديو هذا الدرس غير متاح بعد",
  },
  en: {
    title: "JavaScript from Scratch · Masar",
    lessonOf: (n: number) => `Lesson ${n} of 12`,
    lesson1: "What is JavaScript?",
    lesson5: "Functions",
    about: "About this course",
    chip: /Web Development ›.*·.*Essentials/,
    trainer: "Layla Haddad",
    owner: "Owner of the Web Development path",
    size: "12 lessons · 4.7 h · Free",
    track: "Track this course",
    lessons: "Lessons",
    play: /Play/,
    back: "Courses",
    notFound: "We could not find this course",
    seeAll: "See all courses",
    errorTitle: "The course did not load",
    retry: "Try again",
    unavailable: "This lesson's video is not available yet",
  },
} as const;

const SLUG = "/courses/javascript-from-scratch";

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test("a visitor sees the player poster, lesson, about text, chips, side card and lessons", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto(SLUG);
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByText(copy.lessonOf(1))).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    copy.lesson1,
  );
  await expect(page.getByRole("heading", { name: copy.about })).toBeVisible();
  await expect(page.getByRole("link", { name: copy.chip })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development?topic=javascript"),
  );
  const trainer = page.getByRole("link", { name: new RegExp(copy.trainer) });
  await expect(trainer).toHaveAttribute("href", inLanguage("/trainers/layla-haddad"));
  await expect(trainer).toContainText(copy.owner);
  await expect(page.getByText(copy.size)).toBeVisible();
  const track = page.getByRole("link", { name: copy.track });
  await expect(track).toHaveAttribute(
    "href",
    inLanguage(`/sign-in?next=${encodeURIComponent(SLUG)}`),
  );
  await expect(page.getByRole("button", { name: copy.play })).toBeVisible();
  await expect(page.locator("iframe")).toHaveCount(0);

  const lessons = page
    .getByRole("list")
    .filter({ has: page.getByRole("button", { name: copy.lesson1 }) })
    .getByRole("button");
  await expect(lessons).toHaveCount(12);
  await expect(lessons.first()).toHaveAttribute("aria-current", "true");
  await expect(lessons.first()).toContainText("8:20");
  await expect(
    page.getByRole("link", { name: copy.back, exact: true }).first(),
  ).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("choosing a lesson sets ?lesson=, survives reload and an invalid value shows lesson 1", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto(SLUG);
  await page
    .getByRole("button", { name: copy.lesson5, exact: false })
    .filter({ hasText: "27:05" })
    .click();
  await expect(page).toHaveURL(/lesson=5$/);
  await expect(page.getByText(copy.lessonOf(5))).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    copy.lesson5,
  );
  await page.reload();
  await expect(page.getByText(copy.lessonOf(5))).toBeVisible();
  await expect(
    page
      .getByRole("button", { name: copy.lesson5 })
      .filter({ hasText: "27:05" }),
  ).toHaveAttribute("aria-current", "true");
  await page.goto(`${SLUG}?lesson=99`);
  await expect(page.getByText(copy.lessonOf(1))).toBeVisible();
});

test("the video frame loads only after the play button and resets on a new lesson", async ({
  page,
  lang,
  baseURL,
}) => {
  const copy = COPY[lang];
  const foreign: string[] = [];
  page.on("request", (request) => {
    // Cover images come from the media host; the point here is that no video host is called early.
    if (request.resourceType() === "image") return;
    if (new URL(request.url()).origin !== new URL(baseURL ?? "").origin)
      foreign.push(request.url());
  });
  await page.goto(SLUG);
  await expect(page.getByRole("button", { name: copy.play })).toBeVisible();
  expect(foreign).toEqual([]);
  await page.getByRole("button", { name: copy.play }).click();
  const frame = page.locator("iframe");
  await expect(frame).toHaveCount(1);
  await expect(frame).toHaveAttribute("sandbox", /allow-scripts/);
  await expect(frame).toHaveAttribute("loading", "lazy");
  await expect(frame).toHaveAttribute("title", copy.lesson1);
  await expect(frame).toHaveAttribute(
    "src",
    /^https:\/\/www\.youtube-nocookie\.com\//,
  );
  await page
    .getByRole("button", { name: copy.lesson5 })
    .filter({ hasText: "27:05" })
    .click();
  await expect(frame).toHaveCount(0);
  await expect(page.getByRole("button", { name: copy.play })).toBeVisible();
});

test("a lesson without a video says so instead of showing a play button", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.route("**/api/courses/javascript-from-scratch", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as {
      lessons: { video_url: string | null }[];
    };
    body.lessons = body.lessons.map((lesson, index) =>
      index === 0 ? { ...lesson, video_url: null } : lesson,
    );
    await route.fulfill({ response, json: body });
  });
  await page.goto(SLUG);
  await expect(page.getByText(copy.unavailable)).toBeVisible();
  await expect(page.getByRole("button", { name: copy.play })).toHaveCount(0);
});

test.describe("unknown course", () => {
  test.use({ expectedConsoleErrors: [/status of 404/] });

  test("shows the not-found state with a link to the courses", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await page.goto("/courses/nope-nope");
    await expect(
      page.getByRole("heading", { name: copy.notFound }),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: copy.seeAll })).toHaveAttribute(
      "href",
      inLanguage("/courses"),
    );
    await expectNoSeriousA11yViolations(page);
  });
});

test.describe("failing API", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("a failed load shows the error with a working retry", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    let calls = 0;
    await page.route("**/api/courses/javascript-from-scratch", (route) => {
      calls += 1;
      if (calls === 1)
        return route.fulfill({
          status: 500,
          json: { code: "internal_error", message: "x", fields: {} },
        });
      return route.continue();
    });
    await page.goto(SLUG);
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      copy.lesson1,
    );
  });
});

test("a phone shows one column, the side card before the lessons, and no horizontal scroll", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(SLUG);
  const card = await page.getByRole("link", { name: copy.track }).boundingBox();
  const list = await page
    .getByRole("heading", { name: copy.lessons })
    .or(page.getByText(copy.lessons, { exact: true }))
    .first()
    .boundingBox();
  expect(card?.y).toBeLessThan(list?.y ?? 0);
  expect(card?.x).toBeLessThan(390);
  await expectNoHorizontalScroll(page);
});
