/** Journeys of the topic page `/roadmaps/<path>/<topic>` (step-pages feature topic-page) in Arabic and English. */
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
    js: "أساسيات JavaScript",
    html: "أساسيات HTML و CSS",
    git: "أساسيات Git",
    title: "أساسيات JavaScript · تطوير الويب · تدريج",
    levels: "المستوى",
    essentials: /الأساسيات/,
    practitioner: /التمكّن/,
    mastery: /الإتقان/,
    soon: "عمق أكبر قريباً",
    resourceDetails: "التفاصيل",
    doneWhen: "تعرف أنك أنهيته عندما:",
    watch: "شاهد",
    brief: "اقرأ المطلوب",
    video: "JavaScript في ساعتين",
    target: "هدفك",
    owner: "المدرّب ومالك المسار",
    next: "ArrowLeft",
    community: "من المجتمع",
    article: "شرح مبسّط لـ async/await بالعربية",
    signUpLine: "سجّل لتساهم في هذا الموضوع",
    prompt: "أنشئ حساباً لحفظ تقدّمك",
    details: "تفاصيل الخطوة",
    backToMap: "رجوع إلى الخريطة",
    comesAfter: "يأتي بعد",
    open: "+ ساهم في هذا الموضوع",
    formTitle: "العنوان",
    formUrl: "الرابط",
    formReason: "لماذا يفيد المتعلّمين؟",
    send: "أرسل للمراجعة",
    sent: "أُرسل اقتراحك للمراجعة",
    complete: "علّم هذا المستوى كمكتمل",
    undo: "تراجع",
    notDone: "لم يكتمل",
    levelDone: "أكملت هذا المستوى",
    wellDone: "أحسنت!",
    deeper: /^تعمّق أكثر/,
    lockedNote: /يُفتح بعد أن تكمل/,
    topicMissing: "لم نجد هذه الخطوة",
    pathMissing: "هذا المسار غير متاح بعد أو غير موجود",
    backMap: "رجوع إلى الخريطة",
    backRoadmaps: "العودة إلى المسارات",
    name: "طالب",
  },
  en: {
    js: "JavaScript basics",
    html: "HTML and CSS basics",
    git: "Git basics",
    title: "JavaScript basics · Web Development · Tadrij",
    levels: "Level",
    essentials: /Essentials/,
    practitioner: /Practitioner/,
    mastery: /Mastery/,
    soon: "More depth is coming soon",
    resourceDetails: "Details",
    doneWhen: "You know you are done when:",
    watch: "Watch",
    brief: "Read the brief",
    video: "JavaScript in two hours",
    target: "Your target",
    owner: "Trainer and path owner",
    next: "ArrowRight",
    community: "From the community",
    article: "شرح مبسّط لـ async/await بالعربية",
    signUpLine: "Sign up to contribute to this topic",
    prompt: "Create an account to save your progress",
    details: "Step details",
    backToMap: "Back to the map",
    comesAfter: "Comes after",
    open: "+ Contribute to this topic",
    formTitle: "Title",
    formUrl: "Link",
    formReason: "Why does it help learners?",
    send: "Send for review",
    sent: "Your suggestion was sent for review",
    complete: "Mark this level complete",
    undo: "Undo",
    notDone: "Not done",
    levelDone: "You completed this level",
    wellDone: "Well done!",
    deeper: /^Go deeper/,
    lockedNote: /Unlocks after you complete/,
    topicMissing: "We could not find this step",
    pathMissing: "This path is not open yet or does not exist",
    backMap: "Back to the map",
    backRoadmaps: "Back to Roadmaps",
    name: "Student",
  },
} as const;

const PHONE = { width: 390, height: 844 };
const JS = "/roadmaps/web-development/javascript";

async function csrf(page: Page): Promise<string> {
  return ((await (await page.request.get("/api/csrf")).json()) as { token: string }).token;
}

/** A fresh account, so what the journey changes is its own and seeded data stays as other specs expect. */
async function signUpFresh(page: Page, lang: Language): Promise<void> {
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: {
      display_name: COPY[lang].name,
      email: `topic-${randomUUID()}@mail.example`,
      password: `pw-${randomUUID()}`,
    },
  });
  expect(created.status()).toBe(201);
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

function community(page: Page, lang: Language) {
  return page.getByRole("region", { name: COPY[lang].community });
}

test("a visitor reads the levels, the community per level and sees the sign-up line", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto(`${JS}?level=practitioner`);
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1, name: copy.js })).toBeVisible();
  await expect(page.getByText(copy.comesAfter)).toBeVisible();
  await expect(page.getByRole("link", { name: copy.backToMap }).first()).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development"),
  );
  await expect(page.getByRole("complementary", { name: copy.details })).toBeVisible();
  await expect(page.getByRole("link", { name: copy.prompt })).toHaveAttribute(
    "href",
    /\/sign-up\?path=web-development.*&next=/,
  );
  const tabs = page.getByRole("tablist", { name: copy.levels });
  await expect(tabs.getByRole("tab", { selected: true })).toContainText(copy.practitioner);
  const link = community(page, lang).getByRole("link", { name: copy.article });
  await expect(link).toBeVisible();
  await expect(link).toHaveAttribute("rel", "noopener noreferrer nofollow ugc");
  await expect(
    community(page, lang).getByRole("link", { name: copy.signUpLine }),
  ).toHaveAttribute("href", /\/sign-up\?next=/);
  await expectNoSeriousA11yViolations(page);

  const history = await page.evaluate(() => window.history.length);
  await tabs.getByRole("tab", { name: copy.essentials }).click();
  await expect(page).toHaveURL(/level=essentials/);
  await expect(community(page, lang).getByRole("link", { name: copy.article })).toHaveCount(0);
  expect(await page.evaluate(() => window.history.length)).toBe(history);

  await tabs.getByRole("tab", { selected: true }).focus();
  await page.keyboard.press(copy.next);
  await expect(page).toHaveURL(/level=practitioner/);
  await expect(tabs.getByRole("tab", { selected: true })).toBeFocused();
});

test("a visitor opens a resource's details, its source link and the owner, at the depth they tried", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto(`${JS}?depth=mastery`);
  const tabs = page.getByRole("tablist", { name: copy.levels });
  await expect(tabs.getByRole("tab", { selected: true })).toContainText(copy.mastery);
  await expect(tabs.getByRole("tab", { selected: true })).toContainText(copy.target);
  await expect(
    page.getByRole("complementary", { name: copy.details }).getByText(copy.owner),
  ).toBeVisible();

  await tabs.getByRole("tab", { name: copy.essentials }).click();
  await expect(page.getByText(copy.video)).toBeVisible();
  const toggle = page.getByRole("button", { name: copy.resourceDetails }).first();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByText(copy.doneWhen).first()).toBeVisible();
  const watch = page.getByRole("link", { name: new RegExp(copy.watch) });
  await expect(watch).toHaveAttribute("target", "_blank");
  await expect(watch).toHaveAttribute("rel", "noopener noreferrer");
  await expect(watch).toHaveAttribute("href", /^https:\/\//);
  await page.getByRole("button", { name: copy.brief }).click();
  await expect(
    page.getByRole("button", { name: copy.resourceDetails }).nth(1),
  ).toHaveAttribute("aria-expanded", "true");
  await expectNoSeriousA11yViolations(page);
});

test("the level defaults to ?depth= cut back to the deepest written level", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps/web-development/git?depth=mastery");
  const tabs = page.getByRole("tablist", { name: copy.levels });
  await expect(tabs.getByRole("tab", { selected: true })).toContainText(copy.essentials);
  await tabs.getByRole("tab", { name: copy.mastery }).click();
  await expect(page.getByText(copy.soon)).toBeVisible();
});

test("a signed-in student contributes at the viewed level, and the form resets on a level change", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpFresh(page, lang);
  await page.goto(`${JS}?level=practitioner`);
  const block = community(page, lang);
  await block.getByRole("button", { name: copy.open }).click();
  await expect(block.getByLabel(copy.formTitle)).toBeVisible();
  await page
    .getByRole("tablist", { name: copy.levels })
    .getByRole("tab", { name: copy.essentials })
    .click();
  await expect(block.getByLabel(copy.formTitle)).toHaveCount(0);

  await block.getByRole("button", { name: copy.open }).click();
  await block.getByLabel(copy.formTitle).fill("Topic page guide");
  await block.getByLabel(copy.formUrl).fill(`https://example.org/topic-page-${lang}`);
  await block.getByLabel(copy.formReason).fill("Clear examples for beginners");
  await block.getByRole("button", { name: copy.send }).click();
  await expect(block.getByRole("status").filter({ hasText: copy.sent })).toBeVisible();

  const mine = (await (await page.request.get("/api/me/contributions")).json()) as {
    items: { title: string; depth: number }[];
  };
  expect(mine.items.find((item) => item.title === "Topic page guide")?.depth).toBe(1);
});

test("a student completes a level, undoes it and goes deeper without changing the saved depth", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signUpFresh(page, lang);
  await page.goto("/roadmaps/web-development/html?level=essentials");
  await expect(page.getByRole("link", { name: copy.backToMap }).first()).toHaveAttribute(
    "href",
    /\/my\/roadmap\?path=web-development$/,
  );
  await page.getByRole("button", { name: copy.complete }).click();
  await expect(page.getByText(copy.levelDone)).toBeVisible();
  await expect(page.getByText(copy.wellDone)).toBeVisible();
  await page.getByRole("status").getByRole("button", { name: copy.undo }).click();
  await expect(page.getByRole("button", { name: copy.complete })).toBeVisible();

  await page.getByRole("button", { name: copy.complete }).click();
  await expect(page.getByText(copy.levelDone)).toBeVisible();
  const before = (await (await page.request.get("/api/me/paths/web-development/progress")).json()) as {
    effective_target: string;
  };
  await page.getByRole("button", { name: copy.deeper }).click();
  await expect(page).toHaveURL(/level=practitioner/);
  const after = (await (await page.request.get("/api/me/paths/web-development/progress")).json()) as {
    effective_target: string;
  };
  expect(after.effective_target).toBe(before.effective_target);
  await expectNoSeriousA11yViolations(page);

  await page.goto("/roadmaps/web-development/git?level=essentials");
  await expect(page.getByText(copy.lockedNote)).toBeVisible();
  await expect(page.getByRole("button", { name: copy.complete })).toHaveCount(0);
  await expect(page.getByText(copy.notDone).first()).toBeVisible();
});

test.describe("unknown addresses", () => {
  test.use({ expectedConsoleErrors: [/status of 404/] });

  test("an unknown topic and an unknown path say so, a fork opens the panel", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/roadmaps/web-development/no-such-topic");
    await expect(page.getByRole("heading", { level: 1, name: copy.topicMissing })).toBeVisible();
    await expect(page.getByRole("link", { name: copy.backMap }).last()).toHaveAttribute(
      "href",
      inLanguage("/roadmaps/web-development"),
    );

    await page.goto("/roadmaps/no-such-path/javascript");
    await expect(page.getByRole("heading", { level: 1, name: copy.pathMissing })).toBeVisible();
    await expect(page.getByRole("link", { name: copy.backRoadmaps })).toHaveAttribute(
      "href",
      inLanguage("/roadmaps"),
    );

    await page.goto("/roadmaps/web-development/fork");
    await expect(page).toHaveURL(/\/roadmaps\/web-development\?topic=fork/);
  });
});

test("on a phone the page is one column without sideways scroll", async ({ page }) => {
  await page.setViewportSize(PHONE);
  await page.goto(`${JS}?level=practitioner`);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expectNoHorizontalScroll(page);
  await expectNoSeriousA11yViolations(page);
});
