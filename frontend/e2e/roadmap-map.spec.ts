/** Journeys of the visitor's path map (roadmap-map feature path-map, screen P03) in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test } from "./fixtures";

const COPY = {
  ar: {
    title: "تطوير الويب · مسار",
    web: "تطوير الويب",
    back: "المسارات",
    open: "افتح الخريطة",
    topics: "9 مواضيع",
    curated: "من تنسيق",
    review: "آخر مراجعة: 28 سبتمبر 2026",
    links: "روابط المسار",
    discord: "انضم لمجتمع تطوير الويب",
    depthLabel: "إلى أي عمق تريد أن تصل؟",
    mastery: "الإتقان",
    hours: ["≈ 22 ساعة", "≈ 85 ساعة", "≈ 160 ساعة"],
    cta: "ابدأ هذا المسار",
    mapTab: "الخريطة",
    listTab: "قائمة",
    startHere: "ابدأ من هنا",
    html: "أساسيات HTML و CSS — متاح",
    javascript: "أساسيات JavaScript — مقفل",
    fork: "اختر اتجاهك — مقفل",
    milestone: "جاهز لوظائف الويب للمبتدئين — محطة",
    listRow: "متاح ·",
    notFound: "هذا المسار غير متاح بعد أو غير موجود",
    toRoadmaps: "العودة إلى المسارات",
    next: "ArrowLeft",
  },
  en: {
    title: "Web Development · Masar",
    web: "Web Development",
    back: "Roadmaps",
    open: "Open the map",
    topics: "9 topics",
    curated: "From the curation of",
    review: "Last review: September 28, 2026",
    links: "Path links",
    discord: "Join the Web Development community",
    depthLabel: "How deep do you want to go?",
    mastery: "Mastery",
    hours: ["≈ 22 h", "≈ 85 h", "≈ 160 h"],
    cta: "Start this path",
    mapTab: "Map",
    listTab: "List",
    startHere: "Start here",
    html: "HTML and CSS basics — Available",
    javascript: "JavaScript basics — Locked",
    fork: "Choose your direction — Locked",
    milestone: "Ready for entry-level web jobs — Milestone",
    listRow: "Available ·",
    notFound: "This path is not open yet or does not exist",
    toRoadmaps: "Back to Roadmaps",
    next: "ArrowRight",
  },
} as const;

const PHONE = { width: 390, height: 844 };

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test("a visitor opens the web path from its card and reads the header, links and hours", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps");
  await page
    .getByRole("link", { name: new RegExp(`${copy.open}.*${copy.web}`) })
    .click();
  await expect(page).toHaveURL(/\/roadmaps\/web-development$/);
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.web);
  await expect(page.getByText(copy.topics)).toBeVisible();
  await expect(page.getByText(copy.review)).toBeVisible();
  await expect(page.getByText(copy.curated)).toBeVisible();
  await expect(
    page.getByRole("link", { name: copy.back }).first(),
  ).toBeVisible();

  const links = page.getByRole("list", { name: copy.links }).getByRole("link");
  await expect(links).toHaveCount(3);
  const discord = page.getByRole("link", { name: new RegExp(copy.discord) });
  await expect(discord).toHaveAttribute("target", "_blank");
  await expect(discord).toHaveAttribute("rel", "noopener noreferrer");
  await expect(discord).toHaveAttribute("href", /^https:\/\//);

  for (const hours of copy.hours)
    await expect(page.getByText(hours)).toBeVisible();
  await expect(page.getByRole("link", { name: copy.cta })).toHaveAttribute(
    "href",
    /^\/sign-up\?next=%2Froadmaps%2Fweb-development/,
  );
  await expectNoSeriousA11yViolations(page);
});

test("the depth try-out lives in the address, survives a reload and saves nothing", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const writes: string[] = [];
  page.on("request", (request) => {
    if (request.method() !== "GET") writes.push(request.url());
  });
  await page.goto("/roadmaps/web-development");
  await page
    .getByRole("radiogroup", { name: copy.depthLabel })
    .getByRole("radio", { checked: true })
    .focus();
  await page.keyboard.press(copy.next);
  await expect(page).toHaveURL(/depth=practitioner/);
  await page.keyboard.press(copy.next);
  await expect(page).toHaveURL(/depth=mastery/);
  await page.reload();
  await expect(page.getByRole("radio", { name: copy.mastery })).toBeChecked();
  expect(writes).toEqual([]);
});

test("the map shows each node with its state, the start flag and the fork and milestone", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps/web-development");
  const map = page.getByRole("region", {
    name: lang === "ar" ? "خريطة المسار" : "Roadmap map",
  });
  await expect(map.getByRole("button")).toHaveCount(11);
  await expect(map.getByRole("button", { name: copy.html })).toBeVisible();
  await expect(
    map.getByRole("button", { name: copy.javascript }),
  ).toBeVisible();
  await expect(map.getByRole("button", { name: copy.fork })).toBeVisible();
  await expect(map.getByRole("button", { name: copy.milestone })).toBeVisible();
  await expect(map.getByText(copy.startHere, { exact: true })).toHaveCount(1);

  const html = await map.getByRole("button", { name: copy.html }).boundingBox();
  const javascript = await map
    .getByRole("button", { name: copy.javascript })
    .boundingBox();
  expect(html && javascript).toBeTruthy();
  if (html && javascript) {
    // The trail starts at the reading start edge: the first topic is on the right in Arabic, on the left in English.
    if (lang === "ar") expect(html.x).toBeGreaterThan(javascript.x);
    else expect(html.x).toBeLessThan(javascript.x);
  }
});

test("selecting a topic is kept in the address, Back undoes it, and the list view says the same", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps/web-development");
  await page.getByRole("button", { name: copy.javascript }).click();
  await expect(page).toHaveURL(/topic=javascript/);
  await expect(
    page.getByRole("button", { name: copy.javascript }),
  ).toHaveAttribute("aria-current", "true");
  await page.goBack();
  await expect(page).not.toHaveURL(/topic=/);

  await page.getByRole("tab", { name: copy.listTab }).click();
  await expect(page).toHaveURL(/view=list/);
  const rows = page
    .getByRole("list", {
      name: lang === "ar" ? "المواضيع بترتيب الطريق" : "Topics in route order",
    })
    .getByRole("listitem");
  await expect(rows).toHaveCount(11);
  await expect(rows.first()).toContainText(copy.listRow);
  await rows.nth(2).getByRole("button").click();
  await expect(page).toHaveURL(/topic=git/);
  await expect(rows.nth(2).getByRole("button")).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expectNoSeriousA11yViolations(page);

  await page.goto("/roadmaps/web-development?topic=nonsense&view=list");
  await expect(page.locator("[aria-current='true']")).toHaveCount(0);
});

test("a signed-in viewer sees the map without sign-up prompts", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": csrf.token },
    data: {
      display_name: "Learner",
      email: `learner-${randomUUID()}@mail.example`,
      password: `pw-${randomUUID()}`,
    },
  });
  expect(created.status()).toBe(201);
  await page.goto("/roadmaps/web-development");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.web);
  await expect(page.getByRole("link", { name: copy.cta })).toHaveCount(0);
});

test("the page fits a phone and the map scrolls inside its own box", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.setViewportSize(PHONE);
  await page.goto("/roadmaps/web-development");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.web);
  await expectNoHorizontalScroll(page);
  await page.getByRole("tab", { name: copy.listTab }).click();
  await expectNoHorizontalScroll(page);
  await expectNoSeriousA11yViolations(page);
});

test.describe("API errors the page answers with a state", () => {
  test.use({ expectedConsoleErrors: [/status of (404|500)/] });

  test("an unknown or unopened path shows a clear page with a way back", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await page.goto("/roadmaps/mobile-development");
    await expect(
      page.getByRole("heading", { level: 1, name: copy.notFound }),
    ).toBeVisible();
    await page.getByRole("link", { name: copy.toRoadmaps }).click();
    await expect(page).toHaveURL(/\/roadmaps$/);
    await page.goto("/roadmaps/no-such-path");
    await expect(
      page.getByRole("heading", { level: 1, name: copy.notFound }),
    ).toBeVisible();
  });

  test("a failed load offers a retry", async ({ page, lang }) => {
    await page.route("**/api/paths/web-development/map", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "internal_error", message: "x", fields: {} },
      }),
    );
    await page.goto("/roadmaps/web-development");
    await expect(page.getByRole("alert")).toBeVisible();
    await page.unroute("**/api/paths/web-development/map");
    await page
      .getByRole("button", {
        name: lang === "ar" ? "أعد المحاولة" : "Try again",
      })
      .click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      COPY[lang].web,
    );
  });
});
