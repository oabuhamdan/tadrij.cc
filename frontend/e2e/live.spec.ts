/** Journeys of the Live Training page (live feature 1, screen P06) in Arabic and English; frozen clock Tue 20 Oct 2026 17:00 Amman. */
import { expect, expectNoSeriousA11yViolations, test } from "./fixtures";

const COPY = {
  ar: {
    title: "التدريب المباشر · مسار",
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
    title: "Live Training · Masar",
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
  ).toHaveAttribute("href", "/live");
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
    "/calendar",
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
