/** Journeys of the Trainers directory (trainers feature 1, screen P09) in Arabic and English. */
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    title: "المدرّبون · تدريج",
    heading: "المدرّبون",
    filter: "المجال",
    data: "البيانات",
    software: "تطوير البرمجيات",
    mechanical: "الهندسة الميكانيكية",
    rami: "رامي زايد",
    ramiBadge: "مالك مسار · أنظمة التكييف والتبريد",
    all: "الكل",
    layla: "ليلى حدّاد",
    sara: "سارة منصور",
    badge: "مالك مسار · تطوير الويب",
    errorTitle: "انقطع الطريق للحظة",
    retry: "أعد المحاولة",
    emptyTitle: "لا يوجد مدرّبون هنا بعد",
    showAll: "اعرض الكل",
  },
  en: {
    title: "Trainers · Tadrij",
    heading: "Trainers",
    filter: "Field",
    data: "Data",
    software: "Software development",
    mechanical: "Mechanical engineering",
    rami: "Rami Zayed",
    ramiBadge: "Path owner · HVAC Systems",
    all: "All",
    layla: "Layla Haddad",
    sara: "Sara Mansour",
    badge: "Path owner · Web Development",
    errorTitle: "The road is cut for a moment",
    retry: "Try again",
    emptyTitle: "No trainers here yet",
    showAll: "Show all",
  },
} as const;

test("the directory lists seven trainers with the owner badge and opens a profile link", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/trainers");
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
  ).toHaveAttribute("href", inLanguage("/trainers"));
  await expect(
    page.getByRole("list", { name: copy.heading }).getByRole("link"),
  ).toHaveCount(7);
  const layla = page.getByRole("link", { name: new RegExp(copy.layla) });
  await expect(layla).toHaveAttribute("href", inLanguage("/trainers/layla-haddad"));
  await expect(layla.getByText(copy.badge)).toBeVisible();
  await expect(layla.getByText("JavaScript")).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("choosing a field filters the cards, keeps the URL and falls back to All", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const cards = page
    .getByRole("list", { name: copy.heading })
    .getByRole("link");
  const apiTrainers = async (query: string) =>
    (await (await page.request.get(`/api/trainers?${query}`)).json()) as {
      items: { slug: string }[];
    };
  const dataCount = (await apiTrainers("field=data&limit=100")).items.length;
  const total = (await apiTrainers("limit=100")).items.length;
  const softwareCount = (await apiTrainers("field=software&limit=100")).items.length;
  expect(dataCount).toBeGreaterThan(0);
  expect(dataCount).toBeLessThan(total);

  await page.goto("/trainers");
  const group = page.getByRole("group", { name: copy.filter });
  await expect(
    group.getByRole("button", { name: copy.all, exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(cards).toHaveCount(total);
  await group.getByRole("button", { name: copy.data, exact: true }).click();
  await expect(page).toHaveURL(/field=data/);
  await expect(
    group.getByRole("button", { name: copy.data, exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(cards).toHaveCount(dataCount);
  await expect(
    page.getByRole("link", { name: new RegExp(copy.sara) }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: new RegExp(copy.layla) }),
  ).toHaveCount(0);

  await page.reload();
  await expect(cards).toHaveCount(dataCount);
  await group.getByRole("button", { name: copy.software, exact: true }).click();
  await expect(page).toHaveURL(/field=software/);
  await expect(cards).toHaveCount(softwareCount);
  await group.getByRole("button", { name: copy.mechanical, exact: true }).click();
  await expect(page).toHaveURL(/field=mechanical-engineering/);
  await expect(cards).toHaveCount(1);
  const rami = page.getByRole("link", { name: new RegExp(copy.rami) });
  await expect(rami.getByText(copy.ramiBadge)).toBeVisible();
  await page.goto("/trainers?field=bogus");
  await expect(cards).toHaveCount(total);
  await expect(
    group.getByRole("button", { name: copy.all, exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await page.goto("/trainers?specialty=data");
  await expect(cards).toHaveCount(total);
  await expectNoSeriousA11yViolations(page);
});

test.describe("failing API", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("error with retry and empty state with Show all", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    let calls = 0;
    await page.route("**/api/trainers?*", (route) => {
      calls += 1;
      if (calls <= 2) {
        return route.fulfill({
          status: 500,
          json: { code: "internal_error", message: "x", fields: {} },
        });
      }
      return route.continue();
    });
    await page.goto("/trainers");
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(
      page.getByRole("link", { name: new RegExp(copy.layla) }),
    ).toBeVisible();

    await page.unroute("**/api/trainers?*");
    await page.route("**/api/trainers?*", (route) => {
      const field = new URL(route.request().url()).searchParams.get("field");
      if (field)
        return route.fulfill({
          json: { items: [], total: 0, limit: 100, offset: 0 },
        });
      return route.continue();
    });
    await page.goto("/trainers?field=data");
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    await page.getByRole("button", { name: copy.showAll }).click();
    await expect(page).not.toHaveURL(/field=/);
    await expect(
      page.getByRole("link", { name: new RegExp(copy.layla) }),
    ).toBeVisible();
  });
});

const PROFILE = {
  ar: {
    title: "ليلى حدّاد — ملف المدرّب · تدريج",
    badge: "مالك مسار · تطوير الويب",
    role: "مهندسة واجهات أمامية · 9 سنوات خبرة",
    about: "نبذة",
    topics: "المواضيع",
    upcoming: "الجلسات القادمة",
    back: "المدرّبون",
    openMap: "افتح الخريطة",
    notFound: "الصفحة غير موجودة",
    errorTitle: "انقطع الطريق للحظة",
    retry: "أعد المحاولة",
  },
  en: {
    title: "Layla Haddad — Trainer profile · Tadrij",
    badge: "Path owner · Web Development",
    role: "9 years of experience",
    about: "About",
    topics: "Topics",
    upcoming: "Upcoming sessions",
    back: "Trainers",
    openMap: "Open the map",
    notFound: "Page not found",
    errorTitle: "The road is cut for a moment",
    retry: "Try again",
  },
} as const;

test("a profile opens from the directory and shows header, owned path, about, topics, and upcoming sessions", async ({
  page,
  lang,
}) => {
  const copy = { ...COPY[lang], ...PROFILE[lang] };
  await page.goto("/trainers");
  await page.getByRole("link", { name: new RegExp(copy.layla) }).click();
  await expect(page).toHaveURL(/\/trainers\/layla-haddad$/);
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.layla);
  await expect(page.getByText(copy.badge)).toBeVisible();
  await expect(
    page.getByText(copy.role, { exact: false }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: copy.about }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: copy.topics }),
  ).toBeVisible();

  // Upcoming sessions aside
  const upcomingAside = page.getByRole("complementary", {
    name: copy.upcoming,
  });
  await expect(
    upcomingAside.getByRole("heading", { name: copy.upcoming }),
  ).toBeVisible();
  const sessionLinks = upcomingAside.getByRole("link");
  await expect(sessionLinks).toHaveCount(2);

  await expect(
    page
      .getByRole("banner")
      .getByRole("navigation")
      .first()
      .locator("[aria-current='page']"),
  ).toHaveAttribute("href", inLanguage("/trainers"));
  const external = page
    .getByRole("list")
    .getByRole("link", { name: /LinkedIn/ });
  await expect(external).toHaveAttribute("href", /^https:\/\//);
  await expect(external).toHaveAttribute("target", "_blank");
  await expect(external).toHaveAttribute("rel", "noopener noreferrer");
  await expectNoSeriousA11yViolations(page);
  await page.getByRole("link", { name: copy.openMap }).click();
  await expect(page).toHaveURL(/\/roadmaps\/web-development$/);
});

test("the path card links its owner to the profile", async ({ page, lang }) => {
  await page.goto("/roadmaps");
  await expect(
    page.getByRole("link", { name: COPY[lang].layla }),
  ).toHaveAttribute("href", inLanguage("/trainers/layla-haddad"));
});

test.describe("unknown trainer", () => {
  test.use({ expectedConsoleErrors: [/status of 404/] });

  test("shows the not-found page", async ({ page, lang }) => {
    await page.goto("/trainers/nobody-here");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      PROFILE[lang].notFound,
    );
    await expectNoSeriousA11yViolations(page);
  });
});

test.describe("failing profile API", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("error with retry", async ({ page, lang }) => {
    const copy = { ...COPY[lang], ...PROFILE[lang] };
    let calls = 0;
    await page.route("**/api/trainers/layla-haddad", (route) => {
      calls += 1;
      if (calls === 1)
        return route.fulfill({
          status: 500,
          json: { code: "internal_error", message: "x", fields: {} },
        });
      return route.continue();
    });
    await page.goto("/trainers/layla-haddad");
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      copy.layla,
    );
  });
});
