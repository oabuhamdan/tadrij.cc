/** Journeys of the Live Training page (live feature 1, screen P06) in Arabic and English; frozen clock Tue 20 Oct 2026 17:00 Amman. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    title: "التدريب المباشر · تدريج",
    heading: "تعلّم مع المدرّب، مباشرة",
    github: "أول مستودع لك على GitHub",
    spoken: "باقٍ ساعة و30 دقيقة",
    calendar: "اعرض في التقويم",
    upcoming: "القادمة",
    recordings: "التسجيلات",
    data: "تحليل البيانات",
    add: "أضف إلى التقويم",
    added: "أُضيفت ✓",
    watch: "شاهد التسجيل",
    sql: "شرح عمليات الربط في SQL",
    html: "مقدّمة في HTML و CSS",
    hours: "ساعة",
    rowTime: "الثلاثاء 20",
    errorTitle: "انقطع الطريق للحظة",
    retry: "أعد المحاولة",
    emptyTitle: "لا جلسات قادمة",
    showAll: "اعرض كل المسارات",
  },
  en: {
    title: "Live Training · Tadrij",
    heading: "Learn with the trainer, live",
    github: "Your first GitHub repository",
    spoken: "1 hour and 30 minutes left",
    calendar: "See the calendar",
    upcoming: "Upcoming",
    recordings: "Recordings",
    data: "Data Analysis",
    add: "Add to calendar",
    added: "Added ✓",
    watch: "Watch recording",
    sql: "SQL joins explained",
    html: "Intro to HTML and CSS",
    hours: "Hours",
    rowTime: "Tue 20",
    errorTitle: "The road is cut for a moment",
    retry: "Try again",
    emptyTitle: "No upcoming sessions",
    showAll: "Show all paths",
  },
} as const;

test("the hero shows the next session with its countdown and the upcoming rows follow", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/live");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    copy.heading,
  );
  await expect(
    page
      .getByRole("banner")
      .getByRole("navigation")
      .first()
      .locator("[aria-current='page']"),
  ).toHaveAttribute("href", inLanguage("/live"));
  await expect(
    page.getByRole("heading", { level: 2, name: copy.github }),
  ).toBeVisible();
  const timer = page.getByRole("timer");
  await expect(timer).toHaveAttribute("aria-label", copy.spoken);
  await expect(timer.locator("strong")).toHaveText(["00", "01", "30", "00"]);
  await expect(page.getByRole("tabpanel").getByRole("listitem")).toHaveCount(5);
  await expect(
    page.getByRole("tabpanel").getByText(copy.rowTime).first(),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: copy.calendar })).toHaveAttribute(
    "href",
    inLanguage("/calendar"),
  );
  await page
    .getByRole("tabpanel")
    .getByRole("link", { name: new RegExp(copy.github) })
    .click();
  await expect(page).toHaveURL(/\/live\/first-github-repo$/);
});

test("tabs and path chips filter through the API and live in the URL", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/live");
  await page.getByRole("tab", { name: copy.recordings }).click();
  await expect(page).toHaveURL(/tab=past/);
  await expect(
    page.getByRole("tab", { name: copy.recordings }),
  ).toHaveAttribute("aria-selected", "true");
  const rows = page.getByRole("tabpanel").getByRole("listitem");
  await expect(rows).toHaveCount(2);
  await expect(
    page.getByRole("link", { name: copy.watch }).first(),
  ).toHaveAttribute("href", /\/live\/(html-css-intro|excel-pivot-tables)$/);
  await expect(page.getByRole("tabpanel").getByText(copy.html)).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("tab", { name: copy.upcoming }).click();
  await page.getByRole("button", { name: copy.data }).click();
  await expect(page).toHaveURL(/path=data-analysis/);
  await expect(page.getByRole("button", { name: copy.data })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(rows).toHaveCount(2);
  await expect(page.getByRole("tabpanel").getByText(copy.sql)).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: copy.github }),
  ).toBeVisible();
  await page.reload();
  await expect(rows).toHaveCount(2);
});

test("add to calendar downloads the .ics file and then reads Added", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/live");
  const button = page.getByRole("button", { name: copy.add }).first();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    button.click(),
  ]);
  expect(download.suggestedFilename()).toBe("first-github-repo.ics");
  await expect(
    page.getByRole("button", { name: copy.added }).first(),
  ).toHaveAttribute("aria-pressed", "true");
});

test.describe("failing API", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("error with retry, then an empty filtered list offers all paths", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await page.route("**/api/live/sessions?*", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "internal_error", message: "x", fields: {} },
      }),
    );
    await page.goto("/live");
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    await page.unroute("**/api/live/sessions?*");
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("tabpanel").getByRole("listitem")).toHaveCount(
      5,
    );

    await page.goto("/live?path=unknown-path");
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await page.getByRole("button", { name: copy.showAll }).click();
    await expect(page.getByRole("tabpanel").getByRole("listitem")).toHaveCount(
      5,
    );
  });
});

test("tabs use a roving tabindex and arrow keys that follow the reading direction", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/live");
  const upcoming = page.getByRole("tab", { name: copy.upcoming });
  const recordings = page.getByRole("tab", { name: copy.recordings });
  await expect(upcoming).toHaveAttribute("tabindex", "0");
  await expect(recordings).toHaveAttribute("tabindex", "-1");
  const forward = lang === "ar" ? "ArrowLeft" : "ArrowRight";
  const back = lang === "ar" ? "ArrowRight" : "ArrowLeft";
  await upcoming.focus();
  await page.keyboard.press(forward);
  await expect(recordings).toBeFocused();
  await expect(recordings).toHaveAttribute("aria-selected", "true");
  await expect(page).toHaveURL(/tab=past/);
  await page.keyboard.press(back);
  await expect(upcoming).toBeFocused();
  await expect(upcoming).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("End");
  await expect(recordings).toBeFocused();
  await page.keyboard.press("Home");
  await expect(upcoming).toBeFocused();
});

const SESSION = {
  ar: {
    title: "جلسة Intro to JavaScript Q&A · تدريج",
    chip: "قادمة · بعد يومين",
    before: "قبل الجلسة",
    linked: "تطوير الويب",
    facts: ["الموعد", "المدّة", "المنصّة", "التوقيت"],
    signUp: "سجّل لتنضمّ",
    register: "سجّل",
    registered: "أنت مسجّل",
    cancel: "إلغاء التسجيل",
    note: "رابط الانضمام يظهر للمسجّلين قبل الجلسة بـ 10 دقائق",
    join: "انضم",
    recording: "التسجيل",
    play: "شغّل التسجيل",
    open: "افتح التسجيل",
    soon: "انتهت، التسجيل قريباً",
    failure: "تعذّر تحديث تسجيلك.",
    trainer: "ليلى حدّاد",
  },
  en: {
    title: "Intro to JavaScript Q&A · Tadrij",
    chip: "Upcoming · in 2 days",
    before: "Before the session",
    linked: "Web Development",
    facts: ["When", "Duration", "Platform", "Time zone"],
    signUp: "Sign up to join",
    register: "Register",
    registered: "You're registered",
    cancel: "Cancel registration",
    note: "The join link appears for registrants 10 minutes before the session",
    join: "Join",
    recording: "Recording",
    play: "Play the recording",
    open: "Open the recording",
    soon: "Ended, recording coming soon",
    failure: "We could not update your registration.",
    trainer: "Layla Haddad",
  },
} as const;

/** A new student account made through the API, then signed in on the page's own context. */
async function signedInLearner(page: Page): Promise<void> {
  const learner = {
    email: `learner-${randomUUID()}@mail.example`,
    password: `pw-${randomUUID()}`,
  };
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": csrf.token },
    data: {
      display_name: "Session Learner",
      email: learner.email,
      password: learner.password,
    },
  });
  expect(created.status()).toBe(201);
}

test("a visitor reads the session, sees three countdown boxes and signs up to join", async ({
  page,
  lang,
}) => {
  const copy = SESSION[lang];
  await page.goto("/live/js-qa");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    new RegExp("JavaScript"),
  );
  await expect(page.getByText(copy.chip)).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: copy.before }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: new RegExp(`^${copy.linked} ›`) }),
  ).toHaveAttribute("href", inLanguage("/roadmaps/web-development"));
  for (const label of copy.facts)
    await expect(page.getByRole("term").filter({ hasText: label })).toBeVisible();
  await expect(page.getByRole("timer").locator("strong")).toHaveCount(3);
  await expect(
    page.getByRole("link", { name: new RegExp(copy.trainer) }),
  ).toHaveAttribute("href", inLanguage("/trainers/layla-haddad"));
  await expect(page.getByText(copy.note)).toBeVisible();
  await expect(page.getByRole("link", { name: copy.signUp })).toHaveAttribute(
    "href",
    inLanguage("/sign-in?next=%2Flive%2Fjs-qa"),
  );
  await expectNoSeriousA11yViolations(page);
});

test.describe("unknown session", () => {
  test.use({ expectedConsoleErrors: [/status of 404/] });

  test("shows the not-found page", async ({ page }) => {
    await page.goto("/live/no-such-session");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.locator("iframe")).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
  });
});

test("a student registers, sees the note and cancels", async ({
  page,
  lang,
}) => {
  const copy = SESSION[lang];
  await signedInLearner(page);
  await page.goto("/live/js-qa");
  const register = page.getByRole("button", { name: copy.register, exact: true });
  await register.click();
  await expect(page.getByText(copy.registered)).toBeVisible();
  await expect(page.getByText(copy.note)).toBeVisible();
  await expect(page.getByRole("link", { name: copy.join })).toHaveCount(0);
  await page.reload();
  await expect(page.getByText(copy.registered)).toBeVisible();
  await page.getByRole("button", { name: copy.cancel }).click();
  await expect(register).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test.describe("failing registration", () => {
  test.use({ expectedConsoleErrors: [/status of 5\d\d/] });

  test("the error shows in an alert", async ({ page, lang }) => {
    const copy = SESSION[lang];
    await signedInLearner(page);
    await page.route("**/api/live/sessions/js-qa/registration", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "internal_error", message: "x", fields: {} },
      }),
    );
    await page.goto("/live/js-qa");
    await page.getByRole("button", { name: copy.register, exact: true }).click();
    await expect(page.getByRole("alert")).toContainText(copy.failure);
  });
});

test("a registered student inside the window gets a Join link that opens a new tab safely", async ({
  page,
  lang,
}) => {
  const copy = SESSION[lang];
  await page.route("**/api/live/sessions/first-github-repo", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as Record<string, unknown>;
    await route.fulfill({
      response,
      json: {
        ...body,
        viewer: {
          registered: true,
          can_join: true,
          join_url: "https://zoom.us/j/sample",
        },
      },
    });
  });
  await page.goto("/live/first-github-repo");
  const join = page.getByRole("link", { name: new RegExp(`^${copy.join}`) });
  await expect(join).toHaveAttribute("href", "https://zoom.us/j/sample");
  await expect(join).toHaveAttribute("target", "_blank");
  await expect(join).toHaveAttribute("rel", "noopener noreferrer");
});

test("an ended session loads its recording only on a click, in a sandboxed lazy iframe", async ({
  page,
  lang,
}) => {
  const copy = SESSION[lang];
  await page.goto("/live/html-css-intro");
  await expect(
    page.getByRole("heading", { level: 2, name: copy.recording }),
  ).toBeVisible();
  await expect(page.locator("iframe")).toHaveCount(0);
  await expect(page.getByRole("button", { name: copy.register })).toHaveCount(0);
  await page.getByRole("button", { name: copy.play }).click();
  const frame = page.locator("iframe");
  await expect(frame).toHaveAttribute("loading", "lazy");
  await expect(frame).toHaveAttribute("sandbox", /allow-scripts/);
  await expect(frame).toHaveAttribute("src", /youtube-nocookie\.com\/embed\//);
  await expect(frame).toHaveAttribute("title", /.+/);
  await expectNoSeriousA11yViolations(page);
});

test("a recording that cannot be embedded opens as a link, and an ended session without one says so", async ({
  page,
  lang,
}) => {
  const copy = SESSION[lang];
  await page.route("**/api/live/sessions/html-css-intro", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as Record<string, unknown>;
    await route.fulfill({
      response,
      json: {
        ...body,
        recording_url: "https://example.com/watch/1",
        recording_embed_url: null,
      },
    });
  });
  await page.route("**/api/live/sessions/excel-pivot-tables", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as Record<string, unknown>;
    await route.fulfill({
      response,
      json: {
        ...body,
        recording_url: null,
        recording_embed_url: null,
        has_recording: false,
      },
    });
  });
  await page.goto("/live/html-css-intro");
  const open = page.getByRole("link", { name: new RegExp(copy.open) });
  await expect(open).toHaveAttribute("rel", "noopener noreferrer");
  await expect(open).toHaveAttribute("target", "_blank");
  await expect(page.locator("iframe")).toHaveCount(0);
  await page.goto("/live/excel-pivot-tables");
  await expect(page.getByText(copy.soon)).toBeVisible();
});

const CALENDAR = {
  ar: {
    title: "تقويمنا · تدريج",
    month: "أكتوبر 2026",
    nextMonth: "نوفمبر 2026",
    next: "الشهر التالي",
    previous: "الشهر السابق",
    weekdays: ["السبت", "الأحد", "الإثنين"],
    today: "اليوم · 20 أكتوبر",
    day20: "20 أكتوبر، جلسة واحدة",
    day22: "22 أكتوبر، جلسة واحدة",
    day22Title: "22 أكتوبر",
    github: "أول مستودع لك على GitHub",
    js: "Intro to JavaScript Q&A",
    todayChip: "اليوم",
    upcomingChip: "قادمة",
    details: "التفاصيل والانضمام",
    empty: "لا جلسات في هذا اليوم.",
    list: "كل الجلسات كقائمة",
    retry: "أعد المحاولة",
    errorTitle: "انقطع الطريق للحظة",
  },
  en: {
    title: "Our Calendar · Tadrij",
    month: "October 2026",
    nextMonth: "November 2026",
    next: "Next month",
    previous: "Previous month",
    weekdays: ["Sat", "Sun", "Mon"],
    today: "Today · October 20",
    day20: "October 20, 1 session",
    day22: "October 22, 1 session",
    day22Title: "October 22",
    github: "Your first GitHub repository",
    js: "Intro to JavaScript Q&A",
    todayChip: "Today",
    upcomingChip: "Upcoming",
    details: "Details and join",
    empty: "No sessions on this day.",
    list: "All sessions as a list",
    retry: "Try again",
    errorTitle: "The road is cut for a moment",
  },
} as const;

test("the calendar opens on today with the Saturday-first grid and the GitHub session in the panel", async ({
  page,
  lang,
}) => {
  const copy = CALENDAR[lang];
  await page.goto("/calendar");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 2, name: copy.month })).toBeVisible();
  await expect(page.getByRole("columnheader")).toHaveCount(7);
  await expect(page.getByRole("columnheader").nth(0)).toHaveText(copy.weekdays[0]);
  await expect(page.getByRole("columnheader").nth(1)).toHaveText(copy.weekdays[1]);
  const today = page.getByRole("button", { name: copy.day20 });
  await expect(today).toHaveAttribute("aria-pressed", "true");
  const panel = page.getByRole("complementary");
  await expect(panel.getByRole("heading", { level: 2 })).toHaveText(copy.today);
  await expect(panel.getByText(copy.todayChip, { exact: true })).toBeVisible();
  await expect(panel.getByRole("link", { name: new RegExp(copy.github) })).toHaveAttribute(
    "href",
    inLanguage("/live/first-github-repo"),
  );
  await expect(panel.getByRole("link", { name: copy.list })).toHaveAttribute("href", inLanguage("/live"));
  await expectNoSeriousA11yViolations(page);
});

test("picking a day lists its sessions and the next month is empty", async ({
  page,
  lang,
}) => {
  const copy = CALENDAR[lang];
  await page.goto("/calendar");
  await page.getByRole("button", { name: copy.day22 }).click();
  await expect(page).toHaveURL(/month=2026-10&day=22/);
  const panel = page.getByRole("complementary");
  await expect(panel.getByRole("heading", { level: 2 })).toHaveText(copy.day22Title);
  await expect(panel.getByText(copy.upcomingChip, { exact: true })).toBeVisible();
  await expect(panel.getByText(copy.details)).toBeVisible();
  await panel.getByRole("link", { name: new RegExp(copy.js) }).click();
  await expect(page).toHaveURL(/\/live\/js-qa$/);
  await page.goBack();

  await page.getByRole("button", { name: copy.next }).click();
  await expect(page).toHaveURL(/month=2026-11/);
  await expect(page.getByRole("heading", { level: 2, name: copy.nextMonth })).toBeVisible();
  await expect(page.getByText(copy.empty)).toBeVisible();
  await page.getByRole("button", { name: copy.previous }).click();
  await expect(page.getByRole("heading", { level: 2, name: copy.month })).toBeVisible();
});

test("the grid keeps one tab stop and arrow keys follow the reading direction", async ({
  page,
  lang,
}) => {
  const copy = CALENDAR[lang];
  await page.goto("/calendar");
  const stops = page.getByRole("grid").locator("button[tabindex='0']");
  await expect(stops).toHaveCount(1);
  await page.getByRole("button", { name: copy.day20 }).focus();
  // The next day is to the right in English and to the left in Arabic.
  await page.keyboard.press(lang === "ar" ? "ArrowLeft" : "ArrowRight");
  await expect(page.locator("[data-day='21']")).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator("[data-day='28']")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/day=28/);
});

test("the phone grid shows dots with no horizontal scroll", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/calendar");
  await expect(page.getByRole("grid")).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  await expectNoSeriousA11yViolations(page);
});

test.describe("failing month", () => {
  test.use({ expectedConsoleErrors: [/status of 5\d\d/] });

  test("the grid stays and an alert offers a retry", async ({ page, lang }) => {
    const copy = CALENDAR[lang];
    let fail = true;
    await page.route("**/api/live/calendar**", (route) =>
      fail
        ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } })
        : route.continue(),
    );
    await page.goto("/calendar");
    await expect(page.getByRole("alert")).toContainText(copy.errorTitle);
    await expect(page.getByRole("grid")).toBeVisible();
    fail = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("alert")).toHaveCount(0);
    await expect(page.getByRole("button", { name: copy.day20 })).toBeVisible();
  });
});
