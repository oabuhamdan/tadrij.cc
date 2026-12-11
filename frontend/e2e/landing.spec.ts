/** Journeys of the Home page (landing feature 1, screen P01) in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    title: "خرائط تعلّم بالعربية · تدريج",
    start: "ابدأ مسارك مجاناً",
    panel: "افتح لوحتي",
    map: "شاهد خريطة تطوير الويب",
    who: "يرسمها 3 مدرّبين عبر 3 مسارات مفتوحة",
    stripLabels: [
      "مسارات مفتوحة",
      "محطة على الخرائط",
      "مدرّبون يرعون المسارات",
    ],
    pathsHeading: "مسارات مفتوحة الآن",
    all: "كل المسارات",
    webTitle: "تطوير الويب",
    curated: "بإشراف ليلى حدّاد",
    hours: "من 22 إلى 160 ساعة",
    faq: "هل أحتاج حساباً لأتعلّم؟",
    faqAnswer: "لا. كل المسارات والدورات والتسجيلات مفتوحة.",
    contact: "تواصل معنا",
    closing: "خطوتك الأولى مع تدريج أقرب مما تظن",
    trainer: "كن مدرّباً",
    retry: "أعد المحاولة",
  },
  en: {
    title: "Learning maps in Arabic · Tadrij",
    start: "Start your path for free",
    panel: "Open my panel",
    map: "See the Web Development map",
    who: "Drawn by 3 trainers across 3 open paths",
    stripLabels: ["Open paths", "Stops mapped", "Trainers curating"],
    pathsHeading: "Paths open now",
    all: "All roadmaps",
    webTitle: "Web Development",
    curated: "Curated by Layla Haddad",
    hours: "22 to 160 hours",
    faq: "Do I need an account to learn?",
    faqAnswer: "No. Every path, course and recording is open.",
    contact: "Contact us",
    closing: "Your first step with Tadrij is closer than you think",
    trainer: "Become a trainer",
    retry: "Try again",
  },
} as const;

const PHONE = { width: 390, height: 844 };

/** Waits for the entrance animations to end, so axe measures the final colours, not a fade. */
async function settle(page: Page): Promise<void> {
  await page.evaluate(() =>
    Promise.all(
      document
        .getAnimations()
        .filter(
          (animation) => animation.effect?.getTiming().iterations !== Infinity,
        )
        .map((animation) => animation.finished),
    ),
  );
}

async function signUpAsStudent(page: Page): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": csrf.token },
    data: {
      display_name: "Nour Suleiman",
      email: `learner-${randomUUID()}@mail.example`,
      password: `pw-${randomUUID()}`,
    },
  });
  expect(created.status()).toBe(201);
}

test("a visitor sees the headline, actions, real numbers and open paths", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  await expect(
    page.getByRole("link", {
      name: lang === "ar" ? "رجوع" : "Back",
      exact: true,
    }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("banner").locator("[aria-current='page']"),
  ).toHaveCount(0);
  const hero = page.getByRole("region", {
    name: await page.getByRole("heading", { level: 1 }).innerText(),
  });
  await expect(hero.getByRole("link", { name: copy.start })).toHaveAttribute(
    "href",
    inLanguage("/sign-up"),
  );
  await expect(hero.getByRole("link", { name: copy.map })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development"),
  );
  await expect(hero).toContainText(copy.who);

  const strip = page.getByRole("region", {
    name: lang === "ar" ? "مسار بالأرقام" : "Tadrij in numbers",
  });
  for (const [index, label] of copy.stripLabels.entries()) {
    await expect(strip.getByRole("listitem").nth(index)).toContainText(label);
  }
  const values = strip.getByTestId("landing-stat-animated");
  await expect(values).toHaveText(["3", "18", "3"]);

  const section = page.getByRole("region", { name: copy.pathsHeading });
  await expect(section.getByRole("listitem")).toHaveCount(3);
  await expect(section).not.toContainText(lang === "ar" ? "آخر" : "more open");
  const card = section.getByRole("link", { name: new RegExp(copy.webTitle) });
  await expect(card).toContainText(copy.curated);
  await expect(card).toContainText(copy.hours);
  await expect(section.getByRole("link", { name: copy.all })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps"),
  );
  await settle(page);
  await expectNoSeriousA11yViolations(page);
  await card.click();
  await expect(page).toHaveURL(inLanguage("/roadmaps/web-development"));
});

test("more than three live paths show three and say how many more", async ({ page, lang }) => {
  await page.route("**/api/paths?*", async (route) => {
    const response = await route.fetch();
    const body = (await response.json()) as { items: { slug: string; status: string }[] };
    const live = body.items.filter((item) => item.status === "live");
    const copies = [1, 2, 3].map((n) => ({ ...live[0], slug: `${live[0]?.slug ?? "x"}-copy-${n}` }));
    await route.fulfill({ status: response.status(), json: { ...body, items: [...body.items, ...copies] } });
  });
  await page.goto("/");
  const section = page.getByRole("region", { name: COPY[lang].pathsHeading });
  await expect(section.getByRole("listitem")).toHaveCount(3);
  await expect(section).toContainText(lang === "ar" ? "و3 مسارات مفتوحة أخرى" : "and 3 more open paths");
  const picker = page.getByRole("region", { name: lang === "ar" ? "جرّب: إلى أين تريد أن تصل؟" : "Try it: where do you want to get to?" });
  await expect(picker.getByRole("button", { pressed: true })).toHaveCount(1);
  await expect(picker.getByRole("button", { name: /copy|Copy/ })).toHaveCount(0);
});

test("a signed-in student is sent to the panel instead of sign-up", async ({
  page,
  lang,
}) => {
  await signUpAsStudent(page);
  await page.goto("/");
  const links = page
    .getByRole("main")
    .getByRole("link", { name: COPY[lang].panel });
  await expect(links).toHaveCount(2);
  await expect(links.first()).toHaveAttribute("href", inLanguage("/dashboard"));
  await expect(page.getByRole("link", { name: COPY[lang].start })).toHaveCount(
    0,
  );
});

test("the FAQ opens from the keyboard and the closing links work", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/");
  const summary = page.getByText(copy.faq, { exact: true });
  await summary.focus();
  await expect(page.getByText(copy.faqAnswer)).toBeHidden();
  await page.keyboard.press("Enter");
  await expect(page.getByText(copy.faqAnswer)).toBeVisible();
  await expect(
    page.getByRole("main").getByRole("link", { name: copy.contact }),
  ).toHaveAttribute("href", inLanguage("/contact"));
  await expect(
    page.getByRole("heading", { level: 2, name: copy.closing }),
  ).toBeVisible();
  await page.getByRole("link", { name: copy.trainer }).click();
  await expect(page).toHaveURL(inLanguage("/contact?subject=become_trainer"));
  await expect(page.getByRole("combobox").first()).toHaveValue(
    "become_trainer",
  );
});

test.describe("failures", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("failed stats hide the strip; no live paths hide the paths and the map action", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await page.route("**/api/landing/stats", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "x", message: "x", fields: {} },
      }),
    );
    await page.route("**/api/paths?*", (route) =>
      route.fulfill({ json: { items: [], limit: 4, offset: 0, total: 0 } }),
    );
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByTestId("landing-stat-animated")).toHaveCount(0);
    await expect(page.getByRole("link", { name: copy.map })).toHaveCount(0);
    await expect(
      page.getByRole("heading", { level: 2, name: copy.pathsHeading }),
    ).toHaveCount(0);
    await expect(
      page.getByRole("link", { name: copy.start }).first(),
    ).toBeVisible();
  });

  test("a failed paths call shows an error with retry", async ({
    page,
    lang,
  }) => {
    let fail = true;
    await page.route("**/api/paths?*", (route) =>
      fail
        ? route.fulfill({
            status: 500,
            json: { code: "x", message: "x", fields: {} },
          })
        : route.continue(),
    );
    await page.goto("/");
    const retry = page.getByRole("button", { name: COPY[lang].retry });
    await expect(retry).toHaveCount(2);
    fail = false;
    await retry.first().click();
    await expect(retry).toHaveCount(0);
    await expect(
      page.getByRole("link", { name: new RegExp(COPY[lang].webTitle) }).first(),
    ).toBeVisible();
  });
});

test.describe("reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  test("shows the numbers and the still hiker at once", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByTestId("landing-stat-animated")).toHaveText([
      "3",
      "18",
      "3",
    ]);
  });
});

test("on a phone the page is one column with no sideways scroll", async ({
  page,
}) => {
  await page.setViewportSize(PHONE);
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  const title = await page.getByRole("heading", { level: 1 }).boundingBox();
  const art = await page.locator("svg[viewBox='0 0 640 520']").boundingBox();
  expect(title?.y ?? 0).toBeLessThan(art?.y ?? 0);
  await settle(page);
  await expectNoSeriousA11yViolations(page);
});
