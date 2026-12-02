/** Journeys of the Roadmaps catalogue (roadmaps feature 1, screen P02) in Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    title: "المسارات · مسار",
    heading: "اختر طريقك",
    depthLabel: "اعرض الوقت لعمق",
    mastery: "الإتقان",
    web: "تطوير الويب",
    data: "تحليل البيانات",
    hvac: "أنظمة التكييف والتبريد",
    mobile: "تطوير تطبيقات الجوال",
    filter: "المجال",
    all: "الكل",
    fieldData: "البيانات",
    fieldMechanical: "الهندسة الميكانيكية",
    fieldSoftware: "تطوير البرمجيات",
    emptyField: "لا توجد مسارات في هذا المجال بعد",
    showAll: "اعرض الكل",
    beginners: "للمبتدئين",
    soon: "قريباً",
    hoursEssentials: "ساعة بمستوى الأساسيات",
    hoursMastery: "ساعة بمستوى الإتقان",
    curated: "بإشراف ليلى حدّاد",
    open: "افتح الخريطة",
    notify: "أعلمني عند الافتتاح",
    errorTitle: "انقطع الطريق للحظة",
    retry: "أعد المحاولة",
    emptyTitle: "لا توجد مسارات بعد",
    more: "اعرض مسارات أكثر",
    moreError: "تعذّر تحميل مسارات أخرى.",
    next: "ArrowLeft",
  },
  en: {
    title: "Roadmaps · Masar",
    heading: "Choose your path",
    depthLabel: "Show time for depth",
    mastery: "Mastery",
    web: "Web Development",
    data: "Data Analysis",
    hvac: "HVAC Systems",
    mobile: "Mobile App Development",
    filter: "Field",
    all: "All",
    fieldData: "Data",
    fieldMechanical: "Mechanical engineering",
    fieldSoftware: "Software development",
    emptyField: "No paths in this field yet",
    showAll: "Show all",
    beginners: "For beginners",
    soon: "Coming soon",
    hoursEssentials: "hours at Essentials",
    hoursMastery: "hours at Mastery",
    curated: "Curated by Layla Haddad",
    open: "Open the map",
    notify: "Notify me when it opens",
    errorTitle: "The road is cut for a moment",
    retry: "Try again",
    emptyTitle: "No roadmaps yet",
    more: "Show more paths",
    moreError: "We could not load more paths.",
    next: "ArrowRight",
  },
} as const;

const PHONE = { width: 390, height: 844 };

function card(page: Page, title: string) {
  return page.getByRole("article").filter({
    has: page.getByRole("heading", { level: 2, name: title, exact: true }),
  });
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test("the seeded catalogue shows four cards with Essentials hours and a working map link", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps");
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
  ).toHaveAttribute("href", inLanguage("/roadmaps"));
  await expect(page.getByRole("heading", { level: 2 })).toHaveText([
    copy.web,
    copy.data,
    copy.hvac,
    copy.mobile,
  ]);

  const web = card(page, copy.web);
  await expect(web.getByText(copy.beginners)).toBeVisible();
  await expect(web.getByText("22", { exact: true })).toBeVisible();
  await expect(web.getByText(copy.hoursEssentials)).toBeVisible();
  await expect(web.getByText(copy.curated)).toBeVisible();
  await expect(
    card(page, copy.data).getByText("18", { exact: true }),
  ).toBeVisible();
  await expect(
    web.getByRole("link", { name: new RegExp(`${copy.open}.*${copy.web}`) }),
  ).toHaveAttribute("href", inLanguage("/roadmaps/web-development"));

  const soon = card(page, copy.mobile);
  await expect(soon.getByText(copy.soon).first()).toBeVisible();
  await expect(soon.locator("strong")).toHaveCount(0);
  await expect(
    soon.getByRole("link", {
      name: new RegExp(`${copy.notify}.*${copy.mobile}`),
    }),
  ).toHaveAttribute("href", inLanguage("/contact"));
  await expectNoSeriousA11yViolations(page);
});

test("the depth switch changes every card by keyboard and the URL keeps it", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps");
  const group = page.getByRole("radiogroup", { name: copy.depthLabel });
  await group.getByRole("radio", { checked: true }).focus();
  await page.keyboard.press(copy.next);
  await expect(page).toHaveURL(/depth=practitioner/);
  await page.keyboard.press(copy.next);
  await expect(page).toHaveURL(/depth=mastery/);
  await expect(
    card(page, copy.web).getByText("160", { exact: true }),
  ).toBeVisible();
  await expect(
    card(page, copy.data).getByText("120", { exact: true }),
  ).toBeVisible();
  await expect(card(page, copy.web).getByText(copy.hoursMastery)).toBeVisible();

  await page.reload();
  await expect(
    card(page, copy.web).getByText("160", { exact: true }),
  ).toBeVisible();
  await page.goto("/roadmaps?depth=bogus");
  await expect(
    card(page, copy.web).getByText("22", { exact: true }),
  ).toBeVisible();
});

test("field chips filter the cards, keep ?field= with ?depth= and an unknown field means All", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps?depth=mastery");
  const group = page.getByRole("group", { name: copy.filter });
  const chip = (name: string) =>
    group.getByRole("button", { name, exact: true });
  await expect(chip(copy.all)).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("article")).toHaveCount(4);

  await chip(copy.fieldData).click();
  await expect(page).toHaveURL(/field=data/);
  await expect(page).toHaveURL(/depth=mastery/);
  await expect(chip(copy.fieldData)).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(card(page, copy.data)).toBeVisible();

  await page.reload();
  await expect(chip(copy.fieldData)).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("article")).toHaveCount(1);
  await chip(copy.fieldSoftware).click();
  await expect(page.getByRole("article")).toHaveCount(2);
  await expect(card(page, copy.mobile)).toBeVisible();
  await chip(copy.fieldMechanical).click();
  await expect(page).toHaveURL(/field=mechanical-engineering/);
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(card(page, copy.hvac)).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.goto("/roadmaps?field=bogus");
  await expect(page.getByRole("article")).toHaveCount(4);
  await expect(chip(copy.all)).toHaveAttribute("aria-pressed", "true");
});

test("a field without visible paths shows the filtered empty state with Show all", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  // Whatever the seed holds, a field whose paths are all hidden answers an empty page.
  await page.route("**/api/paths?*", (route) =>
    new URL(route.request().url()).searchParams.has("field")
      ? route.fulfill({ json: { items: [], total: 0, limit: 20, offset: 0 } })
      : route.continue(),
  );
  await page.goto("/roadmaps?field=data&depth=practitioner");
  await expect(
    page.getByRole("heading", { name: copy.emptyField }),
  ).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await page.getByRole("button", { name: copy.showAll }).click();
  await expect(page).not.toHaveURL(/field=/);
  await expect(page).toHaveURL(/depth=practitioner/);
  await expect(page.getByRole("article")).toHaveCount(4);
});

test.describe("failing API", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("loading, error with retry and empty states", async ({ page, lang }) => {
    const copy = COPY[lang];
    let calls = 0;
    await page.route("**/api/paths?*", async (route) => {
      calls += 1;
      if (calls <= 2)
        return route.fulfill({
          status: 500,
          json: { code: "internal_error", message: "x", fields: {} },
        });
      return route.continue();
    });
    await page.goto("/roadmaps");
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(card(page, copy.web)).toBeVisible();

    await page.unroute("**/api/paths?*");
    await page.route("**/api/paths?*", (route) =>
      route.fulfill({ json: { items: [], total: 0, limit: 20, offset: 0 } }),
    );
    await page.goto("/roadmaps");
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });

  test("show more loads the next card and an error keeps the loaded ones", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    const real = await page.request.get("/api/paths?limit=100");
    const all = (await real.json()) as { items: unknown[]; total: number };
    let failNext = false;
    await page.route("**/api/paths?*", (route) => {
      const offset = Number(
        new URL(route.request().url()).searchParams.get("offset"),
      );
      if (offset > 0 && failNext)
        return route.fulfill({
          status: 500,
          json: { code: "internal_error", message: "x", fields: {} },
        });
      return route.fulfill({
        json: {
          items: all.items.slice(offset, offset + 1),
          total: all.total,
          limit: 1,
          offset,
        },
      });
    });
    await page.goto("/roadmaps");
    await expect(page.getByRole("heading", { level: 2 })).toHaveCount(1);
    failNext = true;
    await page.getByRole("button", { name: copy.more }).click();
    await expect(page.getByText(copy.moreError)).toBeVisible();
    await expect(page.getByRole("heading", { level: 2 })).toHaveCount(1);
    failNext = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("heading", { level: 2 })).toHaveCount(2);
    await page.getByRole("button", { name: copy.more }).click();
    await expect(page.getByRole("heading", { level: 2 })).toHaveCount(3);
    await page.getByRole("button", { name: copy.more }).click();
    await expect(page.getByRole("heading", { level: 2 })).toHaveCount(4);
    await expect(page.getByRole("button", { name: copy.more })).toHaveCount(0);
  });
});

test("on a phone the drawing stacks above the text and nothing scrolls sideways", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.setViewportSize(PHONE);
  await page.goto("/roadmaps");
  const web = card(page, copy.web);
  await expect(web).toBeVisible();
  const image = web.locator("img");
  await expect(image).toHaveAttribute("alt", "");
  await expect(image).toHaveAttribute("loading", "lazy");
  const art = await web.locator("img, svg[viewBox='0 0 300 160']").first().boundingBox();
  const title = await web.getByRole("heading").boundingBox();
  expect(art && title && art.y + art.height <= title.y).toBe(true);
  await expectNoHorizontalScroll(page);
});

test("the trail starts at the inline start of the drawing", async ({
  page,
  lang,
}) => {
  await page.goto("/roadmaps");
  const svg = page.locator("article svg[viewBox='0 0 300 160']").first();
  await expect(svg).toHaveCSS(
    "transform",
    lang === "en" ? "matrix(-1, 0, 0, 1, 0, 0)" : "none",
  );
});

const STOPS = {
  ar: {
    count: "9",
    label: "محطات على الطريق",
    dataCount: "5",
    show: "اعرض محطات الطريق",
    hide: "أخفِ المحطات",
    list: "محطات تطوير الويب",
    fourth: "React أو Node.js",
  },
  en: {
    count: "9",
    label: "stops on the way",
    dataCount: "5",
    show: "Show the stops on the way",
    hide: "Hide the stops",
    list: "Stops on Web Development",
    fourth: "React or Node.js",
  },
} as const;

test("a live card counts its stops and the toggle lists the steps, alternatives joined", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const stops = STOPS[lang];
  await page.goto("/roadmaps");
  const web = card(page, copy.web);
  await expect(web.getByText(stops.label, { exact: true })).toBeVisible();
  await expect(web.locator("strong").nth(1)).toHaveText(stops.count);
  await expect(card(page, copy.data).locator("strong").nth(1)).toHaveText(
    stops.dataCount,
  );

  const toggle = web.getByRole("button", { name: stops.show });
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(web.getByRole("list", { name: stops.list })).toBeHidden();
  await toggle.focus();
  await page.keyboard.press("Enter");
  const list = web.getByRole("list", { name: stops.list });
  await expect(list.getByRole("listitem")).toHaveCount(6);
  await expect(list.getByRole("listitem").nth(3)).toHaveText(stops.fourth);
  await expect(web.getByRole("button", { name: stops.hide })).toHaveAttribute(
    "aria-expanded",
    "true",
  );
  await expect(
    card(page, copy.data).getByRole("button", { name: stops.show }),
  ).toHaveAttribute("aria-expanded", "false");

  await page.setViewportSize(PHONE);
  await expectNoHorizontalScroll(page);
  await expectNoSeriousA11yViolations(page);

  await web.getByRole("button", { name: stops.hide }).click();
  await expect(list).toBeHidden();
});

test("the coming-soon card shows no stops and a live card without steps no toggle", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const stops = STOPS[lang];
  await page.route("**/api/paths?*", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.items[0].steps = [];
    await route.fulfill({ response, json: body });
  });
  await page.goto("/roadmaps");
  await expect(card(page, copy.web)).toBeVisible();
  await expect(page.getByRole("button", { name: stops.show })).toHaveCount(2);
  await expect(card(page, copy.mobile).getByRole("button")).toHaveCount(0);
  await expect(
    card(page, copy.mobile).getByText(stops.label, { exact: true }),
  ).toHaveCount(0);
  await expect(
    card(page, copy.web).getByRole("button", { name: stops.show }),
  ).toHaveCount(0);
});
