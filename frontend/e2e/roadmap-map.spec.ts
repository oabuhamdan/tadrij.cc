/** Journeys of the visitor's path map (roadmap-map feature path-map, screen P03) in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Locator, Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  addressPrefix,
  inLanguage,
  test,
} from "./fixtures";

const COPY = {
  ar: {
    title: "تطوير الويب · تدريج",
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
    title: "Web Development · Tadrij",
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
    new RegExp(`^${addressPrefix()}\\/sign-up\\?path=web-development(&depth=\\w+)?&next=%2Froadmaps%2Fweb-development`),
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
  await expect(map.locator("[data-node]")).toHaveCount(11);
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

// Feature topic-panel: the panel beside the map, the phone sheet, levels, resources, fork and milestone.
const PANEL = {
  ar: {
    aside: "تفاصيل الموضوع",
    js: "أساسيات JavaScript",
    htmlTitle: "أساسيات HTML و CSS",
    jsNode: /أساسيات JavaScript — مقفل/,
    htmlNode: /أساسيات HTML و CSS — متاح/,
    forkNode: /اختر اتجاهك — مقفل/,
    milestoneNode: /جاهز لوظائف الويب للمبتدئين — محطة/,
    locked: "يُفتح بالترتيب عندما تبدأ المسار. يمكنك تصفّح محتواه الآن.",
    close: "إغلاق",
    back: "رجوع إلى الخريطة",
    levels: "المستوى",
    essentials: "الأساسيات",
    mastery: "الإتقان",
    target: "هدفك",
    video: "JavaScript في ساعتين",
    details: "التفاصيل",
    done: "تعرف أنك أنهيته عندما:",
    watch: "شاهد",
    brief: "اقرأ المطلوب",
    visitorCta: "أنشئ حساباً لحفظ تقدّمك",
    owner: "المدرّب ومالك المسار",
    soonTitle: "عمق أكبر قريباً",
    comesAfter: "يأتي بعد",
    fork: "اختر اتجاهك",
    forkAsk: "إلى أين تريد أن تتّجه؟",
    forkNote: "سجّل لتختار فرعك. يمكنك تصفّح الفرعين الآن.",
    branch: "React",
    milestone: "محطة نهاية المرحلة الأولى.",
    missing: "لم نجد هذا الموضوع",
    next: "ArrowLeft",
    community: "من المجتمع",
    lockedChip: "مقفل",
    hours: /≈ \d+ ساعة/,
    openStep: "افتح الخطوة",
    essentialsRadio: "الأساسيات",
  },
  en: {
    aside: "Topic details",
    js: "JavaScript basics",
    htmlTitle: "HTML and CSS basics",
    jsNode: /JavaScript basics — Locked/,
    htmlNode: /HTML and CSS basics — Available/,
    forkNode: /Choose your direction — Locked/,
    milestoneNode: /Ready for entry-level web jobs — Milestone/,
    locked:
      "Opens in order once you start the path. You can browse its content now.",
    close: "Close",
    back: "Back to the map",
    levels: "Level",
    essentials: "Essentials",
    mastery: "Mastery",
    target: "Your target",
    video: "JavaScript in two hours",
    details: "Details",
    done: "You know you are done when:",
    watch: "Watch",
    brief: "Read the brief",
    visitorCta: "Create an account to save your progress",
    owner: "Trainer and path owner",
    soonTitle: "More depth is coming soon",
    comesAfter: "Comes after",
    fork: "Choose your direction",
    forkAsk: "Where do you want to head?",
    forkNote: "Sign up to choose your branch. You can browse both now.",
    branch: "React",
    milestone: "The end of the first stage.",
    missing: "We could not find that topic",
    next: "ArrowRight",
    community: "From the community",
    lockedChip: "Locked",
    hours: /≈ \d+ h/,
    openStep: "Open step",
    essentialsRadio: "Essentials",
  },
} as const;

/** The one-line goal the API holds for a topic's level, in the page's language. */
async function levelGoal(
  page: Page,
  topic: string,
  depth: string,
  lang: "ar" | "en",
): Promise<string> {
  const response = await page.request.get(
    `/api/paths/web-development/topics/${topic}`,
  );
  const detail = (await response.json()) as {
    levels: { depth: string; summary: { ar: string; en: string } }[];
  };
  const level = detail.levels.find((item) => item.depth === depth);
  return level?.summary[lang] ?? "";
}

test("a topic opens beside the map as a summary with Open step and closes with Escape", async ({
  page,
  lang,
}) => {
  const copy = PANEL[lang];
  await page.goto("/roadmaps/web-development?depth=mastery");
  await page.getByRole("button", { name: copy.jsNode }).click();
  const aside = page.getByRole("complementary", { name: copy.aside });
  await expect(aside).toBeVisible();
  await expect(page).toHaveURL(/topic=javascript/);
  await expect(
    aside.getByRole("heading", { level: 2, name: copy.js }),
  ).toBeVisible();
  await expect(aside.getByText(copy.lockedChip, { exact: true })).toBeVisible();
  await expect(
    aside.getByText(await levelGoal(page, "javascript", "mastery", lang)),
  ).toBeVisible();
  await expect(aside.getByText(copy.hours)).toBeVisible();
  await expect(aside.getByRole("link", { name: copy.openStep })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development/javascript?level=mastery"),
  );
  // The summary has no depth switch, description, resources, community, owner or sign-up prompt.
  await expect(aside.getByRole("tablist")).toHaveCount(0);
  await expect(aside.getByText(copy.owner)).toHaveCount(0);
  await expect(aside.getByText(copy.community)).toHaveCount(0);
  await expect(aside.getByText(copy.video)).toHaveCount(0);
  await expect(aside.getByText(copy.comesAfter)).toHaveCount(0);
  await expect(aside.getByText(copy.locked)).toHaveCount(0);
  await expect(aside.getByRole("link", { name: copy.visitorCta })).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);

  await page.keyboard.press("Escape");
  await expect(aside).toHaveCount(0);
  await expect(page).not.toHaveURL(/topic=/);
  await expect(page.getByRole("button", { name: copy.jsNode })).toBeFocused();
});

test("the panel follows the depth at the top of the page and says when that depth is not written", async ({
  page,
  lang,
}) => {
  const copy = PANEL[lang];
  await page.goto("/roadmaps/web-development?topic=git&depth=mastery");
  const aside = page.getByRole("complementary", { name: copy.aside });
  await expect(aside.getByText(copy.soonTitle)).toBeVisible();
  await expect(aside.getByRole("link", { name: copy.openStep })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development/git?level=essentials"),
  );

  // A stale `?level=` on a map address is ignored; the page's depth decides.
  await page.goto("/roadmaps/web-development?topic=javascript&level=essentials&depth=practitioner");
  await expect(aside.getByRole("link", { name: copy.openStep })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development/javascript?level=practitioner"),
  );
  await expect(
    aside.getByText(await levelGoal(page, "javascript", "practitioner", lang)),
  ).toBeVisible();

  // Changing the depth at the top updates the open panel at once.
  await page.getByRole("radio", { name: copy.essentialsRadio }).click();
  await expect(aside.getByRole("link", { name: copy.openStep })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development/javascript?level=essentials"),
  );
  await expect(
    aside.getByText(await levelGoal(page, "javascript", "essentials", lang)),
  ).toBeVisible();

  await aside.getByRole("button", { name: copy.close }).click();
  await expect(page.getByRole("complementary")).toHaveCount(0);
});

test("the fork lists its branches and a branch opens its topic; the milestone shows its description", async ({
  page,
  lang,
}) => {
  const copy = PANEL[lang];
  await page.goto("/roadmaps/web-development");
  await page.getByRole("button", { name: copy.forkNode }).click();
  const aside = page.getByRole("complementary", { name: copy.aside });
  await expect(aside.getByText(copy.forkAsk)).toBeVisible();
  await expect(aside.getByText(copy.forkNote)).toBeVisible();
  await expect(aside.getByRole("tablist")).toHaveCount(0);
  await aside
    .getByRole("list")
    .getByRole("button", { name: new RegExp(copy.branch) })
    .click();
  await expect(page).toHaveURL(/topic=react/);

  // The map is centred on the branch; focusing the far node pans it into view.
  const milestoneNode = page.getByRole("button", { name: copy.milestoneNode });
  await milestoneNode.focus();
  await milestoneNode.click();
  await expect(aside.getByText(copy.milestone)).toBeVisible();
  await expect(aside.getByRole("tablist")).toHaveCount(0);
});

test("an unknown topic in the address shows a message and no panel", async ({
  page,
  lang,
}) => {
  await page.goto("/roadmaps/web-development?topic=nonsense");
  await expect(page.getByText(PANEL[lang].missing)).toBeVisible();
  await expect(page.getByRole("complementary")).toHaveCount(0);
});

test.describe("a topic that fails to load", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("a failed topic load offers a retry inside the panel and the map stays usable", async ({
    page,
    lang,
  }) => {
    const copy = PANEL[lang];
    await page.route("**/api/paths/web-development/topics/html", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "internal_error", message: "x", fields: {} },
      }),
    );
    await page.goto("/roadmaps/web-development?topic=html");
    const aside = page.getByRole("complementary", { name: copy.aside });
    // The query client retries a 5xx once after a 1 s backoff before showing the error, so in a
    // loaded parallel run the alert can arrive after the default 5 s; the assertion is unchanged.
    await expect(aside.getByRole("alert")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("button", { name: copy.jsNode })).toBeEnabled();
    await page.unroute("**/api/paths/web-development/topics/html");
    await aside
      .getByRole("button", {
        name: lang === "ar" ? "أعد المحاولة" : "Try again",
      })
      .click();
    await expect(aside.getByRole("link", { name: copy.openStep })).toBeVisible();
  });
});

test("on a phone the topic is a bottom sheet with a trapped focus that Escape and Back close", async ({
  page,
  lang,
}) => {
  const copy = PANEL[lang];
  await page.setViewportSize(PHONE);
  await page.goto("/roadmaps/web-development");
  await page.getByRole("button", { name: copy.htmlNode }).click();
  const sheet = page.getByRole("dialog", { name: copy.htmlTitle });
  await expect(sheet).toBeVisible();
  await expect(sheet.getByRole("button", { name: copy.back })).toBeFocused();
  await expect(sheet.getByRole("link", { name: copy.openStep })).toBeVisible();
  await expect(sheet.getByRole("tablist")).toHaveCount(0);
  await expectNoHorizontalScroll(page);
  await expectNoSeriousA11yViolations(page);
  for (let index = 0; index < 40; index += 1) {
    await page.keyboard.press("Tab");
    const inside = await page.evaluate(
      () => document.activeElement?.closest("dialog") !== null,
    );
    expect(inside, "focus stays in the sheet").toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(sheet).toHaveCount(0);
  await expect(page).not.toHaveURL(/topic=/);

  await page.getByRole("button", { name: copy.htmlNode }).click();
  await sheet.getByRole("button", { name: copy.back }).click();
  await expect(sheet).toHaveCount(0);
});

const VIEW = {
  ar: {
    region: "خريطة المسار",
    zoomIn: "تكبير",
    zoomOut: "تصغير",
    fit: "ملاءمة الخريطة كلها",
    html: "أساسيات HTML و CSS — متاح",
    startWith: "ابدأ بـ أساسيات HTML و CSS",
    hintPhone: "اسحب للتنقّل · قرّب بإصبعين",
    chip: "العمق: الأساسيات",
  },
  en: {
    region: "Roadmap map",
    zoomIn: "Zoom in",
    zoomOut: "Zoom out",
    fit: "Fit the whole map",
    html: "HTML and CSS basics — Available",
    startWith: "Start with HTML and CSS basics",
    hintPhone: "Drag to move · pinch with two fingers",
    chip: "Depth: Essentials",
  },
} as const;

/** The box of a moving element once it has stopped moving. */
async function stableBox(locator: Locator) {
  let last = await locator.boundingBox();
  await expect
    .poll(async () => {
      const box = await locator.boundingBox();
      const still = box?.y === last?.y && box?.x === last?.x;
      last = box;
      return still;
    })
    .toBe(true);
  return last;
}

/** How big the first node is drawn compared with its 88 px design size: the map's zoom. */
async function zoomOf(page: Page, name: string): Promise<number> {
  const box = await page
    .getByRole("region", { name })
    .locator("[data-node]")
    .first()
    .boundingBox();
  return (box?.width ?? 0) / 88;
}

test("zoom buttons, wheel, drag and keyboard move the map, and a small movement is still a click", async ({
  page,
  lang,
}) => {
  const copy = VIEW[lang];
  await page.goto("/roadmaps/web-development");
  const map = page.getByRole("region", { name: copy.region });
  const html = map.getByRole("button", { name: copy.html });
  await expect(html).toBeVisible();
  const mapBox = await map.boundingBox();
  const start = await html.boundingBox();
  expect(mapBox && start).toBeTruthy();
  if (!mapBox || !start) return;
  // First load shows the start node inside the box, at its reading-start side.
  expect(start.x).toBeGreaterThanOrEqual(mapBox.x);
  expect(start.x + start.width).toBeLessThanOrEqual(mapBox.x + mapBox.width);
  const middle = mapBox.x + mapBox.width / 2;
  if (lang === "ar") expect(start.x).toBeGreaterThan(middle);
  else expect(start.x).toBeLessThan(middle);
  expect(await zoomOf(page, copy.region)).toBeCloseTo(1, 1);

  const zoomIn = map.getByRole("button", { name: copy.zoomIn });
  const zoomOut = map.getByRole("button", { name: copy.zoomOut });
  for (let index = 0; index < 4; index += 1) {
    if (await zoomIn.isEnabled()) await zoomIn.click();
  }
  await expect(zoomIn).toBeDisabled();
  await expect.poll(() => zoomOf(page, copy.region)).toBeCloseTo(1.6, 1);
  for (let index = 0; index < 8; index += 1) {
    if (await zoomOut.isEnabled()) await zoomOut.click();
  }
  await expect(zoomOut).toBeDisabled();
  await expect.poll(() => zoomOf(page, copy.region)).toBeCloseTo(0.6, 1);
  await map.getByRole("button", { name: copy.fit }).click();
  await expect.poll(() => zoomOf(page, copy.region)).toBeGreaterThan(0.6);

  // The wheel zooms and the page does not scroll.
  await map.scrollIntoViewIfNeeded();
  const box = (await map.boundingBox()) ?? mapBox;
  await page.mouse.move(middle, box.y + box.height / 2);
  const before = await zoomOf(page, copy.region);
  const scrollBefore = await page.evaluate(() => window.scrollY);
  await page.mouse.wheel(0, -200);
  await expect.poll(() => zoomOf(page, copy.region)).toBeGreaterThan(before);
  expect(await page.evaluate(() => window.scrollY)).toBe(scrollBefore);

  // Dragging empty ground pans; a drag over a node is not a click.
  const node = await html.boundingBox();
  if (!node) return;
  const ground = { x: box.x + 20, y: box.y + box.height - 20 };
  await page.mouse.move(ground.x, ground.y);
  await page.mouse.down();
  await page.mouse.move(ground.x + 60, ground.y - 30, { steps: 5 });
  await page.mouse.up();
  const moved = await html.boundingBox();
  expect(moved && Math.round(moved.x - node.x)).toBe(60);
  await expect(page).not.toHaveURL(/topic=/);
  await page.mouse.move(moved ? moved.x + 20 : 0, moved ? moved.y + 20 : 0);
  await page.mouse.down();
  await page.mouse.move((moved?.x ?? 0) + 60, (moved?.y ?? 0) + 60, {
    steps: 5,
  });
  await page.mouse.up();
  await expect(page).not.toHaveURL(/topic=/);

  // A plain click on a node still selects it.
  await map.getByRole("button", { name: copy.fit }).click();
  await html.click();
  await expect(page).toHaveURL(/topic=html/);
  await page.keyboard.press("Escape");
  await expect(html).toBeFocused();

  // With the map focused the arrow keys pan and plus and minus zoom.
  await map.focus();
  // Focusing scrolls the page to the map; measure only once that scroll has ended.
  await expect
    .poll(async () => {
      const before = await page.evaluate(() => window.scrollY);
      await page.waitForTimeout(200);
      return before === (await page.evaluate(() => window.scrollY));
    })
    .toBe(true);
  const beforeKeys = await stableBox(html);
  await page.keyboard.press("ArrowDown");
  await expect
    .poll(async () => (await html.boundingBox())?.y ?? 0)
    .toBeLessThan((beforeKeys?.y ?? 0) - 40);
  const keyZoom = await zoomOf(page, copy.region);
  await page.keyboard.press("-");
  await expect.poll(() => zoomOf(page, copy.region)).toBeLessThan(keyZoom);
  await expectNoSeriousA11yViolations(page);
});

test("on a phone the map runs top to bottom, the start button and the hint do not cover the start flag", async ({
  page,
  lang,
}) => {
  const copy = VIEW[lang];
  await page.setViewportSize(PHONE);
  await page.goto("/roadmaps/web-development");
  const map = page.getByRole("region", { name: copy.region });
  const html = map.getByRole("button", { name: copy.html });
  await expect(html).toBeVisible();
  // design M02: the map and the start button are on the first screen, not below a tall header.
  const mapBox = await map.boundingBox();
  const startBox = await map
    .getByRole("button", { name: copy.startWith })
    .boundingBox();
  expect(mapBox && mapBox.y < PHONE.height / 2).toBe(true);
  expect(startBox && startBox.y + startBox.height <= PHONE.height).toBe(true);
  const first = await html.boundingBox();
  const second = await map.locator("[data-node]").nth(1).boundingBox();
  expect(first && second && first.y < second.y).toBe(true);
  await expectNoHorizontalScroll(page);

  const flag = await map
    .getByText(lang === "ar" ? "ابدأ من هنا" : "Start here", { exact: true })
    .boundingBox();
  const hint = await map.getByText(copy.hintPhone).boundingBox();
  const button = await map
    .getByRole("button", { name: copy.startWith })
    .boundingBox();
  expect(flag && hint && button).toBeTruthy();
  if (flag && hint && button) {
    expect(hint.y).toBeGreaterThan(flag.y + flag.height);
    expect(button.y).toBeGreaterThan(flag.y + flag.height);
  }

  // Zoom out, wander off, then the floating button brings the start node back.
  await map.getByRole("button", { name: copy.zoomOut }).click();
  await map.getByRole("button", { name: copy.startWith }).click();
  await expect
    .poll(async () => (await html.boundingBox())?.width ?? 0)
    .toBeCloseTo(88, -1);
  await expectNoSeriousA11yViolations(page);

  // The depth lives in a chip with the same switch in a popover.
  await page.getByRole("button", { name: copy.chip }).click();
  await expect(page.getByRole("radiogroup")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("radiogroup")).toHaveCount(0);
});

test("a path without a listed owner shows no owner row, in the header, the panel and the topic page", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  let ownerName = "";
  const withoutOwner = async (route: import("@playwright/test").Route) => {
    const response = await route.fetch();
    const body = await response.json();
    ownerName = body.owner?.name?.[lang] ?? ownerName;
    await route.fulfill({ response, json: { ...body, owner: null } });
  };
  await page.route("**/api/paths/web-development/map", withoutOwner);
  await page.route("**/api/paths/web-development/topics/html", withoutOwner);

  await page.goto("/roadmaps/web-development?topic=html");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.web);
  await expect(page.getByRole("complementary")).toBeVisible();
  await expect(page.getByText(copy.curated)).toHaveCount(0);
  expect(ownerName).not.toBe("");
  await expect(page.getByText(ownerName)).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);

  await page.goto("/roadmaps/web-development/html?level=essentials");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByText(ownerName)).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
});
