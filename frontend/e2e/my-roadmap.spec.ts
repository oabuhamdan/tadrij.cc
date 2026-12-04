/** Journeys of the student's page `/my/roadmap` (my-roadmap feature my-map, screen S03) in Arabic and English. */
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
    title: "تطوير الويب · تدريج",
    crumb: "مساري: تطوير الويب",
    back: "لوحتي",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    progress: "التقدّم في المسار",
    towardPractitioner: "نحو «التمكّن»",
    towardEssentials: "نحو «الأساسيات»",
    towardMastery: "نحو «الإتقان»",
    depthGroup: "إلى أي عمق تريد أن تصل؟",
    mastery: "الإتقان",
    toast: "هدفك الآن «الإتقان». يمكنك تغييره في أي وقت.",
    continuePrefix: "تابع:",
    done: "مكتمل",
    available: "متاح",
    locked: "مقفل",
    listTab: "قائمة",
    startHere: "ابدأ من هنا",
    emptyTitle: "لا يوجد مسار مفتوح بعد",
    browse: "تصفّح المسارات",
    name: "طالب",
    complete: "علّم هذا المستوى كمكتمل",
    undo: "تراجع",
    levelDone: "أكملت هذا المستوى",
    wellDone: "أحسنت!",
    deeper: /^تعمّق أكثر: «?التمكّن»? \(اختياري\)$/,
    lockedNote: /يُفتح بعد أن تكمل/,
    forkLocked: /يُفتح الاختيار بعد إكمال/,
    forkOpen: "يمكنك تجربة الفرع الآخر لاحقاً دون أن تفقد تقدّمك.",
    notDone: "لم يكتمل",
    openStep: "افتح الخطوة",
    javascript: "أساسيات JavaScript",
    backend: /Node\.js/,
    frontend: /React/,
  },
  en: {
    title: "Web Development · Tadrij",
    crumb: "My roadmap: Web Development",
    back: "Dashboard",
    signInTitle: "Sign in to open your panel",
    progress: "Progress on this path",
    towardPractitioner: "toward Practitioner",
    towardEssentials: "toward Essentials",
    towardMastery: "toward Mastery",
    depthGroup: "How deep do you want to go?",
    mastery: "Mastery",
    toast: "Your target is now Mastery. You can change it anytime.",
    continuePrefix: "Continue:",
    done: "Completed",
    available: "Available",
    locked: "Locked",
    listTab: "List",
    startHere: "Start here",
    emptyTitle: "No live path yet",
    browse: "Browse roadmaps",
    name: "Student",
    complete: "Mark this level complete",
    undo: "Undo",
    levelDone: "You completed this level",
    wellDone: "Well done!",
    deeper: /^Go deeper: Practitioner \(optional\)$/,
    lockedNote: /Unlocks after you complete/,
    forkLocked: /The choice opens after you finish/,
    forkOpen: "You can try the other branch later without losing progress.",
    notDone: "Not done",
    openStep: "Open step",
    javascript: "JavaScript basics",
    backend: /Node\.js/,
    frontend: /React/,
  },
} as const;

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const AMBER = "rgb(224, 138, 30)";

async function csrf(page: Page): Promise<string> {
  return (
    (await (await page.request.get("/api/csrf")).json()) as { token: string }
  ).token;
}

/** Signs in through the API as the seeded demo student (read-only use: rings and states). */
async function signInAsDemo(page: Page): Promise<void> {
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { email: "nour@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** A fresh account (so its target and progress are its own) that has completed Essentials of HTML. */
async function signUpWithHtmlDone(page: Page, lang: Language): Promise<void> {
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: {
      display_name: COPY[lang].name,
      email: `learner-${randomUUID()}@mail.example`,
      password: `pw-${randomUUID()}`,
    },
  });
  expect(created.status()).toBe(201);
  const done = await page.request.put(
    "/api/me/paths/web-development/topics/html/levels/essentials",
    {
      headers: { "X-CSRF-Token": await csrf(page) },
    },
  );
  expect(done.status()).toBe(200);
}

/** How many ring arcs of a node are drawn in the "completed" amber. */
async function completedArcs(page: Page, slug: string): Promise<number> {
  return page
    .locator(`[data-node="${slug}"] circle`)
    .evaluateAll(
      (circles, amber) =>
        circles.filter((circle) => getComputedStyle(circle).stroke === amber)
          .length,
      AMBER,
    );
}

async function serverPercent(page: Page): Promise<number> {
  const body = (await (
    await page.request.get("/api/me/paths/web-development/progress")
  ).json()) as { percent: number };
  return body.percent;
}

test("a visitor at /my/roadmap is asked to sign in", async ({ page, lang }) => {
  await page.goto("/my/roadmap");
  await expect(
    page.getByRole("heading", { name: COPY[lang].signInTitle }),
  ).toBeVisible();
});

test("the seeded student sees the panel, progress, filled and available nodes and rings", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  await page.goto("/my/roadmap");
  await expect(page).toHaveTitle(copy.title);
  await expect(
    page.getByRole("link", { name: copy.back }).first(),
  ).toHaveAttribute("href", inLanguage("/dashboard"));
  await expect(page.getByText(copy.crumb, { exact: true })).toBeVisible();
  await expect(
    page.getByRole("link", { name: /^(مساري وتقدّمي|My path and progress)$/ }),
  ).toHaveAttribute("aria-current", "page");

  const bar = page.getByRole("progressbar", { name: copy.progress });
  await expect(bar).toHaveAttribute(
    "aria-valuenow",
    String(await serverPercent(page)),
  );
  await expect(
    page.getByRole("button", { name: new RegExp(`^${copy.continuePrefix}`) }),
  ).toBeVisible();

  await expect(page.locator('[data-node="html"]')).toContainText(copy.done);
  await expect(page.locator('[data-node="javascript"]')).toContainText(
    copy.done,
  );
  await expect(page.locator('[data-node="git"]')).toContainText(copy.available);
  await expect(page.locator('[data-node="react"]')).toContainText(copy.locked);
  await expect(page.getByText(copy.startHere, { exact: true })).toHaveCount(0);
  expect(await completedArcs(page, "html")).toBe(2);
  expect(await completedArcs(page, "javascript")).toBe(1);
  expect(await completedArcs(page, "git")).toBe(0);

  await page.getByRole("tab", { name: copy.listTab }).click();
  await expect(
    page
      .getByRole("list")
      .getByRole("button", { name: /Git|جيت/ })
      .first(),
  ).toContainText(copy.available);
  await page.getByRole("tab", { name: /^(الخريطة|Map)$/ }).click();
  await expectNoSeriousA11yViolations(page);
});

test("Continue opens the next topic's page at its level", async ({
  page,
  lang,
}) => {
  await signInAsDemo(page);
  await page.goto("/my/roadmap");
  await page
    .getByRole("button", { name: new RegExp(`^${COPY[lang].continuePrefix}`) })
    .click();
  await expect(page).toHaveURL(
    new RegExp(`${inLanguage("/roadmaps/web-development/javascript")}\\?level=practitioner$`),
  );
  await expect(
    page.getByRole("heading", { level: 1, name: COPY[lang].javascript }),
  ).toBeVisible();
});

test("changing the target saves it, shows the toast, updates the percent and leaves the rings", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpWithHtmlDone(page, lang);
  await page.goto("/my/roadmap");
  await expect(page.getByText(copy.towardEssentials)).toBeVisible();
  expect(await completedArcs(page, "html")).toBe(1);

  await page.getByRole("radio", { name: new RegExp(copy.mastery) }).click();
  await expect(page.getByText(copy.toast)).toBeVisible();
  await expect(page.getByText(copy.towardMastery)).toBeVisible();
  await expect(
    page.getByRole("radio", { name: new RegExp(copy.mastery) }),
  ).toBeChecked();
  const percent = await serverPercent(page);
  await expect(
    page.getByRole("progressbar", { name: copy.progress }),
  ).toHaveAttribute("aria-valuenow", String(percent));
  expect(await completedArcs(page, "html")).toBe(1);

  await page.reload();
  await expect(page.getByText(copy.towardMastery)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test.describe("server errors", () => {
  test.use({ expectedConsoleErrors: [/status of (500|404)/] });

  test("a failed save puts the switch back and shows the error", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signUpWithHtmlDone(page, lang);
    await page.goto("/my/roadmap");
    await expect(page.getByText(copy.towardEssentials)).toBeVisible();
    await page.route("**/api/me/paths/web-development/target", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "server_error", message: "x", fields: {} },
      }),
    );
    await page.getByRole("radio", { name: new RegExp(copy.mastery) }).click();
    await expect(
      page.getByRole("status").filter({ hasText: /./ }).first(),
    ).toBeVisible();
    await expect(page.getByText(copy.towardEssentials)).toBeVisible();
  });

  test("an unknown ?path shows the empty state with a link to the roadmaps", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signInAsDemo(page);
    await page.goto("/my/roadmap?path=no-such-path");
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: copy.browse })).toHaveAttribute(
      "href",
      inLanguage("/roadmaps"),
    );
  });
});

/** Completes Essentials of the given topics through the API for the signed-in account. */
async function completeEssentials(page: Page, topics: string[]): Promise<void> {
  for (const topic of topics) {
    const response = await page.request.put(
      `/api/me/paths/web-development/topics/${topic}/levels/essentials`,
      { headers: { "X-CSRF-Token": await csrf(page) } },
    );
    expect(response.status()).toBe(200);
  }
}

/** A branch button inside the fork panel (not the map node or the neighbour link of the same name). */
function branch(page: Page, name: RegExp) {
  return page.locator("aside button[aria-pressed]").filter({ hasText: name });
}

async function nodeState(page: Page, slug: string): Promise<string> {
  return (await page.locator(`[data-node="${slug}"]`).textContent()) ?? "";
}

const JAVASCRIPT_PAGE = "/roadmaps/web-development/javascript?level=essentials";

test("complete a level on its page, undo from the toast, and the map shows it", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpWithHtmlDone(page, lang);
  await page.goto("/my/roadmap");
  await expect(page.locator('[data-node="git"]')).toContainText(copy.locked);
  const before = await serverPercent(page);

  await page.goto(JAVASCRIPT_PAGE);
  const button = page.getByRole("button", { name: copy.complete });
  await button.dblclick();
  await expect(page.getByText(copy.levelDone)).toBeVisible();
  await expect(page.getByText(copy.wellDone)).toBeVisible();
  expect(await serverPercent(page)).toBeGreaterThan(before);
  await expectNoSeriousA11yViolations(page);

  await page
    .getByRole("status")
    .getByRole("button", { name: copy.undo })
    .click();
  await expect(page.getByRole("button", { name: copy.complete })).toBeVisible();
  expect(await serverPercent(page)).toBe(before);

  await page.getByRole("button", { name: copy.complete }).click();
  await expect(page.getByText(copy.levelDone)).toBeVisible();
  await page.goto("/my/roadmap");
  await expect(page.locator('[data-node="javascript"]')).toContainText(
    copy.done,
  );
  await expect(page.locator('[data-node="git"]')).toContainText(copy.available);
  await expect(
    page.getByRole("progressbar", { name: copy.progress }),
  ).toHaveAttribute("aria-valuenow", String(await serverPercent(page)));
});

test("a student's panel is the summary with the state and Open step, and nothing to complete", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpWithHtmlDone(page, lang);
  await page.goto("/my/roadmap?topic=html");
  const aside = page.getByRole("complementary", {
    name: /^(تفاصيل الموضوع|Topic details)$/,
  });
  await expect(aside.getByText(copy.done, { exact: true })).toBeVisible();
  await expect(aside.getByRole("link", { name: copy.openStep })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development/html?level=essentials"),
  );
  await expect(aside.getByRole("button", { name: copy.complete })).toHaveCount(0);
  await expect(aside.getByRole("button", { name: copy.deeper })).toHaveCount(0);
  await expect(aside.getByRole("tablist")).toHaveCount(0);

  await page.goto("/my/roadmap?topic=git");
  await expect(aside.getByText(copy.locked, { exact: true })).toBeVisible();
  await expect(aside.getByText(copy.lockedNote)).toHaveCount(0);
  await expect(aside.getByRole("link", { name: copy.openStep })).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("the fork is disabled until Git is done, then a branch can be chosen and changed", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpWithHtmlDone(page, lang);
  await page.goto("/my/roadmap?topic=fork");
  await expect(page.getByText(copy.forkLocked)).toBeVisible();
  await expect(branch(page, copy.backend)).toBeDisabled();

  await completeEssentials(page, ["javascript", "git"]);
  await page.reload();
  await expect(page.getByText(copy.forkOpen)).toBeVisible();
  await branch(page, copy.frontend).click();
  await expect(page).toHaveURL(/topic=react$/);
  await expect(page.locator('[data-node="react"]')).toContainText(
    copy.available,
  );
  expect(await nodeState(page, "node")).toContain(copy.locked);

  await page.goto("/my/roadmap?topic=fork");
  await expect(branch(page, copy.frontend)).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await branch(page, copy.backend).click();
  await expect(page.locator('[data-node="node"]')).toContainText(
    copy.available,
  );
  await expectNoSeriousA11yViolations(page);
});
