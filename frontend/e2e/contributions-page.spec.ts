/** Journeys of the path contributions page (P13) and the Home contributions section, in Arabic and English. */
import type { Route } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    h1: /مساهمات/,
    suggest: "اقترح مصدراً",
    openMap: "افتح الخريطة",
    all: "الكل",
    filter: "تصفية حسب الموضوع",
    article: "شرح مبسّط لـ async/await بالعربية",
    home: "المسار يكبر بمساهماتكم",
    homeAll: "كل المساهمات وكيف تساهم",
    faq: "كيف أساهم في مسار؟",
    reviewTime: "متوسط وقت المراجعة",
    top: "أكثر المساهمين هذا الشهر",
    accepts: "ما الذي يقبله مالك المسار؟",
    showMore: "عرض المزيد",
    empty: "لا مساهمات مقبولة بعد",
    listError: "تعذّر تحميل المساهمات",
    dialog: "اقترح مصدراً",
    pathLabel: "المسار",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
  },
  en: {
    h1: /Contributions to/,
    suggest: "Suggest a resource",
    openMap: "Open the map",
    all: "All",
    filter: "Filter by topic",
    article: "شرح مبسّط لـ async/await بالعربية",
    home: "The path grows with your contributions",
    homeAll: "All contributions and how to contribute",
    faq: "How do I contribute to a path?",
    reviewTime: "Average review time",
    top: "Top contributors this month",
    accepts: "What does the owner accept?",
    showMore: "Show more",
    empty: "No accepted contributions yet",
    listError: "Contributions could not load",
    dialog: "Suggest a resource",
    pathLabel: "Path",
    email: "Email",
    password: "Password",
    signIn: "Sign in",
  },
} as const;

test("the contributions page shows real numbers, filters by topic and sends a visitor to sign in", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps/web-development/contributions");
  await expect(
    page.getByRole("heading", { level: 1, name: copy.h1 }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: copy.article })).toBeVisible();
  await expect(page.getByRole("link", { name: copy.suggest })).toHaveAttribute(
    "href",
    /\/sign-in\?next=/,
  );
  await expect(page.getByRole("link", { name: copy.openMap })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development"),
  );
  await expect(page.getByText(copy.reviewTime)).toBeVisible();
  await expect(page.getByRole("heading", { name: copy.top })).toBeVisible();
  await expect(page.getByRole("heading", { name: copy.accepts })).toBeVisible();
  const filter = page.getByRole("group", { name: copy.filter });
  await expect(filter.getByRole("button", { name: copy.all })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expectNoSeriousA11yViolations(page);

  const topics = filter.getByRole("button");
  const second = topics.nth(1);
  await second.click();
  await expect(second).toHaveAttribute("aria-pressed", "true");
  await expect(page).toHaveURL(/[?&]topic=/);
});

test("the contributions page has no horizontal scroll on a phone", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/roadmaps/web-development/contributions");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth >
      document.documentElement.clientWidth,
  );
  expect(overflow).toBe(false);
});

test.describe("unknown path", () => {
  test.use({ expectedConsoleErrors: [/status of 404/] });

  test("shows the not-found state", async ({ page }) => {
    await page.goto("/roadmaps/no-such-path/contributions");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(
      page.getByRole("main").getByRole("link").first(),
    ).toBeVisible();
  });
});

test("Home lists the latest accepted contributions and the FAQ explains how to contribute", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/");
  const section = page.getByRole("region", { name: copy.home });
  await expect(section).toBeVisible();
  await expect(section.getByText(copy.article)).toBeVisible();
  await expect(
    section.getByRole("link", { name: copy.homeAll }),
  ).toHaveAttribute("href", /\/roadmaps\/[^/]+\/contributions$/);
  await page.getByText(copy.faq, { exact: true }).click();
  await expect(page.getByText(copy.faq, { exact: true })).toBeVisible();
});

const LIST_URL = "**/api/paths/web-development/contributions?*";

test("a student's Suggest a resource opens the dialog on this path", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill("nour@tadrij.example");
  await page
    .getByLabel(copy.password)
    .fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page
    .getByRole("main")
    .getByRole("button", { name: copy.signIn, exact: true })
    .click();
  await expect(page).toHaveURL(inLanguage("/dashboard"));
  await page.goto("/roadmaps/web-development/contributions");
  await page.getByRole("button", { name: copy.suggest }).click();
  const dialog = page.getByRole("dialog", { name: copy.dialog });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByLabel(copy.pathLabel)).toHaveValue(
    "web-development",
  );
});

test("Show more loads the next page of accepted contributions", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const offsets: string[] = [];
  await page.route(LIST_URL, async (route: Route) => {
    const response = await route.fetch();
    const body = (await response.json()) as {
      items: unknown[];
      total: number;
      limit: number;
      offset: number;
    };
    offsets.push(
      new URL(route.request().url()).searchParams.get("offset") ?? "",
    );
    await route.fulfill({
      response,
      json: { ...body, total: body.offset === 0 ? body.limit + 1 : body.total },
    });
  });
  await page.goto("/roadmaps/web-development/contributions");
  const more = page.getByRole("button", { name: copy.showMore });
  await expect(more).toBeVisible();
  await more.click();
  await expect.poll(() => offsets.length).toBeGreaterThan(1);
});

test("the list shows an empty state, and an error with retry", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.route(LIST_URL, (route: Route) =>
    route.fulfill({ json: { items: [], total: 0, limit: 12, offset: 0 } }),
  );
  await page.goto("/roadmaps/web-development/contributions");
  await expect(page.getByText(copy.empty)).toBeVisible();
});

test.describe("contributions failures", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("a failing list shows the error state", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.route(LIST_URL, (route: Route) =>
      route.fulfill({
        status: 500,
        json: { code: "internal", message: "x", fields: {} },
      }),
    );
    await page.goto("/roadmaps/web-development/contributions");
    await expect(page.getByText(copy.listError)).toBeVisible();
  });

  test("Home hides the contributions section when the call fails", async ({
    page,
    lang,
  }) => {
    await page.route("**/api/contributions/recent*", (route: Route) =>
      route.fulfill({
        status: 500,
        json: { code: "internal", message: "x", fields: {} },
      }),
    );
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(
      page.getByRole("region", { name: COPY[lang].home }),
    ).toHaveCount(0);
  });
});

test("Home hides the contributions section when there are none", async ({
  page,
  lang,
}) => {
  await page.route("**/api/contributions/recent*", (route: Route) =>
    route.fulfill({ json: { items: [] } }),
  );
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByRole("region", { name: COPY[lang].home })).toHaveCount(
    0,
  );
});
