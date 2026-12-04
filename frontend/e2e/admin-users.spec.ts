/** Journeys of the admin Users and roles screen (admin-users feature 1, screen A02) in Arabic and English. */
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
    title: "المستخدمون والأدوار · تدريج",
    heading: "المستخدمون والأدوار",
    subtitle:
      "الدور يحدّد اللوحات التي يراها الشخص. يمكن للشخص أن يحمل أكثر من دور.",
    search: "ابحث عن مستخدم",
    filter: "الدور",
    pills: [
      "الكل (7)",
      "طلاب (2)",
      "مدرّبون (4)",
      "مالكو مسارات (2)",
      "مشرفون (1)",
    ],
    trainers: "مدرّبون (4)",
    owners: "مالكو مسارات (2)",
    all: "الكل (7)",
    layla: "ليلى حدّاد",
    nour: "نور سليمان",
    webPath: "تطوير الويب",
    joinedLayla: "مارس 2026",
    ownerTag: "مالك مسار",
    back: "الإحصائيات",
    emptyTitle: "لا أحد يطابق بحثك",
    clear: "مسح التصفية",
    errorTitle: "تعذّر تحميل القائمة",
    retry: "أعد المحاولة",
    more: "اعرض المزيد",
    moreError: "تعذّر تحميل المزيد من الأشخاص.",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
  },
  en: {
    title: "Users and roles · Tadrij",
    heading: "Users and roles",
    subtitle:
      "The role decides which panels a person sees. A person can hold more than one role.",
    search: "Search for a user",
    filter: "Role",
    pills: [
      "All (7)",
      "Students (2)",
      "Trainers (4)",
      "Path owners (2)",
      "Admins (1)",
    ],
    trainers: "Trainers (4)",
    owners: "Path owners (2)",
    all: "All (7)",
    layla: "ليلى حدّاد",
    nour: "نور سليمان",
    webPath: "Web Development",
    joinedLayla: "March 2026",
    ownerTag: "Path owner",
    back: "Statistics",
    emptyTitle: "No one matches",
    clear: "Clear filters",
    errorTitle: "The list did not load",
    retry: "Try again",
    more: "Show more",
    moreError: "We could not load more people.",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
  },
} as const;

const ROLES = {
  ar: {
    title: "تعديل الأدوار",
    legend: "الأدوار",
    editOf: (name: string) => `تعديل أدوار ${name}`,
    save: "حفظ",
    saved: "تم تحديث الأدوار",
    trainer: "مدرّب",
    admin: "مشرف",
    noOwner: "ليس مالكاً. يُعيَّن المالكون من كل مسار.",
    ownsPaths: "أعد إسناد مسارات هذا الشخص قبل إزالة دور المدرّب.",
    ownAdmin: "لا يمكنك إزالة دور المشرف عن حسابك.",
  },
  en: {
    title: "Edit roles",
    legend: "Roles",
    editOf: (name: string) => `Edit roles of ${name}`,
    save: "Save",
    saved: "Roles updated",
    trainer: "Trainer",
    admin: "Admin",
    noOwner: "Not an owner. Owners are set on each path.",
    ownsPaths: "Reassign this person's paths before removing the trainer role.",
    ownAdmin: "You cannot remove your own admin role.",
  },
} as const;

const PHONE = { width: 390, height: 844 };
const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const API = "**/api/admin/users*";

/** Signs in as a seeded demo account through the API (cookies land in the page's context). */
async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

function rowsOf(page: Page) {
  return page
    .getByRole("table")
    .getByRole("row")
    .filter({ has: page.getByRole("rowheader") });
}

type RoleCountsBody = Record<
  "all" | "student" | "trainer" | "owner" | "admin",
  number
>;

/** The pill totals the API reports for each role, read as the signed-in admin through the page. */
async function roleCounts(page: Page): Promise<RoleCountsBody> {
  const response = await page.request.get("/api/admin/users?limit=1");
  expect(response.ok()).toBe(true);
  const body = (await response.json()) as { counts: RoleCountsBody };
  return body.counts;
}

const PILL_ORDER = ["all", "student", "trainer", "owner", "admin"] as const;

/** The exact label of pill `index`: its fixed words from the copy plus that role's API total. */
function pillLabel(
  label: string,
  index: number,
  counts: RoleCountsBody,
): string {
  const words = label.replace(/\s*\(\d+\)$/, "");
  return `${words} (${counts[PILL_ORDER[index] ?? "all"]})`;
}

/** The seven seeded accounts only: other specs sign people up in the same database. */
function seededRowsOf(page: Page) {
  return rowsOf(page).filter({
    hasText: /(ahmad|khaled|layla|muna|nour|omar|sara)@tadrij\.example/,
  });
}

/**
 * Load every page of the directory ("Show more" until it is gone). The order is newest first
 * (spec: `created_at` desc), so accounts other specs sign up push the seeded ones past page one.
 */
async function showEveryAccount(page: Page, moreLabel: string): Promise<void> {
  await expect(rowsOf(page).first()).toBeVisible();
  const more = page.getByRole("button", { name: moreLabel });
  while (await more.isVisible()) {
    const before = await rowsOf(page).count();
    await more.click();
    await expect(rowsOf(page)).not.toHaveCount(before);
  }
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

/** A page of synthetic accounts: `total` people, served `limit` at a time from `offset`. */
function fakePage(url: URL, total: number) {
  const offset = Number(url.searchParams.get("offset") ?? 0);
  const limit = Number(url.searchParams.get("limit") ?? 20);
  const items = Array.from(
    { length: Math.max(0, Math.min(limit, total - offset)) },
    (_, index) => ({
      id: offset + index + 1,
      display_name: `Person ${offset + index + 1}`,
      email: `person${offset + index + 1}@tadrij.example`,
      roles: ["student"],
      paths: [],
      created_at: "2026-10-01T07:00:00Z",
    }),
  );
  return {
    items,
    total,
    limit,
    offset,
    counts: { all: total, student: total, trainer: 0, owner: 0, admin: 0 },
  };
}

test.describe("as the seeded admin", () => {
  // The two failure journeys answer 500 on purpose; the browser logs each as a console error.
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test.beforeEach(async ({ page }) => {
    await signInAs(page, "muna@tadrij.example");
  });

  test("the directory shows the seven accounts in the admin panel with counts, roles, paths and join month", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await page.goto("/admin/users");
    await showEveryAccount(page, copy.more);
    await expect(page).toHaveTitle(copy.title);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      copy.heading,
    );
    await expect(page.getByText(copy.subtitle)).toBeVisible();
    await expect(
      page.getByRole("complementary").locator("[aria-current='page']"),
    ).toHaveAttribute("href", inLanguage("/admin/users"));
    await expect(
      page.getByRole("link", { name: copy.back, exact: true }).first(),
    ).toHaveAttribute("href", inLanguage("/admin"));

    const pills = page
      .getByRole("group", { name: copy.filter })
      .getByRole("button");
    const counts = await roleCounts(page);
    await expect(pills).toHaveText(
      copy.pills.map((label, i) => pillLabel(label, i, counts)),
    );
    await expect(pills.first()).toHaveAttribute("aria-pressed", "true");

    await expect(seededRowsOf(page)).toHaveCount(7);
    const layla = rowsOf(page).filter({ hasText: copy.layla });
    await expect(layla).toContainText(copy.ownerTag);
    await expect(layla).toContainText(copy.webPath);
    await expect(layla).toContainText(copy.joinedLayla);
    await expect(layla.locator("[dir='ltr']")).toHaveText(
      "layla@tadrij.example",
    );
    await expect(
      seededRowsOf(page).filter({ hasText: copy.nour }),
    ).toContainText("—");
    await expect(rowsOf(page)).toHaveCount(counts.all);
    await expectNoSeriousA11yViolations(page);
  });

  test("search and role pills write the address, narrow the table and survive a reload", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await page.goto("/admin/users");
    await showEveryAccount(page, copy.more);
    await expect(seededRowsOf(page)).toHaveCount(7);

    await page.getByRole("searchbox", { name: copy.search }).fill("layla@");
    await expect(page).toHaveURL(/[?&]q=layla%40/);
    await expect(rowsOf(page)).toHaveCount(1);
    await expect(
      page.getByRole("button", {
        name: pillLabel(copy.pills[0] ?? "", 0, await roleCounts(page)),
        exact: true,
      }),
    ).toBeVisible();

    await page.getByRole("button", { name: copy.owners }).click();
    await expect(page).toHaveURL(/role=owner/);
    await expect(
      page.getByRole("button", { name: copy.owners }),
    ).toHaveAttribute("aria-pressed", "true");

    await page.reload();
    await expect(
      page.getByRole("searchbox", { name: copy.search }),
    ).toHaveValue("layla@");
    await expect(
      page.getByRole("button", { name: copy.owners }),
    ).toHaveAttribute("aria-pressed", "true");
    await expect(rowsOf(page)).toHaveCount(1);

    await page.getByRole("searchbox", { name: copy.search }).fill("zzz-nobody");
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await page.getByRole("button", { name: copy.clear }).click();
    await showEveryAccount(page, copy.more);
    await expect(seededRowsOf(page)).toHaveCount(7);
    await expect(
      page.getByRole("searchbox", { name: copy.search }),
    ).toHaveValue("");
    await expect(page).not.toHaveURL(/[?&](q|role)=/);
  });

  test("Show more loads the next twenty, and a failing next page shows an inline retry", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    let failNext = false;
    await page.route(API, async (route) => {
      const url = new URL(route.request().url());
      if (failNext && url.searchParams.get("offset") !== "0")
        return route.fulfill({
          status: 500,
          json: { code: "server_error", message: "x", fields: {} },
        });
      return route.fulfill({ json: fakePage(url, 34) });
    });
    await page.goto("/admin/users");
    await expect(rowsOf(page)).toHaveCount(20);
    failNext = true;
    await page.getByRole("button", { name: copy.more }).click();
    await expect(page.getByText(copy.moreError)).toBeVisible();
    failNext = false;
    await page.getByRole("button", { name: copy.retry, exact: true }).click();
    await expect(rowsOf(page)).toHaveCount(34);
    await expect(page.getByRole("button", { name: copy.more })).toHaveCount(0);
  });

  test("a failed load shows an error with retry, and retrying shows the table", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    let fail = true;
    await page.route(API, (route) =>
      fail
        ? route.fulfill({
            status: 500,
            json: { code: "server_error", message: "x", fields: {} },
          })
        : route.continue(),
    );
    await page.goto("/admin/users");
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    fail = false;
    await page.getByRole("button", { name: copy.retry, exact: true }).click();
    await showEveryAccount(page, copy.more);
    await expect(seededRowsOf(page)).toHaveCount(7);
  });

  test("Edit roles grants and revokes trainer, shows each guard's reason, and keeps focus", async ({
    page,
    lang,
  }) => {
    const copy = ROLES[lang];
    await page.goto("/admin/users");
    await showEveryAccount(page, COPY[lang].more);
    await expect(seededRowsOf(page)).toHaveCount(7);
    const nour = seededRowsOf(page).filter({ hasText: COPY[lang].nour });
    const opener = nour.getByRole("button", {
      name: copy.editOf("نور سليمان"),
    });
    await opener.click();
    const dialog = page.getByRole("dialog", { name: copy.title });
    await expect(
      dialog.getByRole("group", { name: copy.legend }),
    ).toBeVisible();
    await expect(dialog).toContainText("nour@tadrij.example");
    await expect(dialog).toContainText(copy.noOwner);
    const save = dialog.getByRole("button", { name: copy.save, exact: true });
    await expect(save).toBeDisabled();
    await expectNoSeriousA11yViolations(page);

    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(opener).toBeFocused();

    await opener.click();
    await dialog.getByRole("checkbox", { name: copy.trainer }).check();
    await save.click();
    await expect(dialog).toBeHidden();
    await expect(page.getByText(copy.saved)).toBeVisible();
    await expect(nour).toContainText(copy.trainer);
    await expect(
      page.getByRole("button", { name: COPY[lang].pills[2] ?? "" }),
    ).toHaveCount(0);

    await opener.click();
    await dialog.getByRole("checkbox", { name: copy.trainer }).uncheck();
    await save.click();
    await expect(dialog).toBeHidden();
    await expect(nour).not.toContainText(copy.trainer);
  });

  test.describe("guard refusal", () => {
    test.use({ expectedConsoleErrors: [/status of 409/] });
    test("a guard's reason shows inline in the dialog and nothing changes", async ({
      page,
      lang,
    }) => {
      const copy = ROLES[lang];
      await page.goto("/admin/users");
      await showEveryAccount(page, COPY[lang].more);
      const layla = rowsOf(page).filter({ hasText: COPY[lang].layla });
      await layla
        .getByRole("button", { name: copy.editOf(COPY[lang].layla) })
        .click();
      const dialog = page.getByRole("dialog", { name: copy.title });
      await expect(dialog).toContainText(COPY[lang].webPath);
      await dialog.getByRole("checkbox", { name: copy.trainer }).uncheck();
      await dialog
        .getByRole("button", { name: copy.save, exact: true })
        .click();
      await expect(dialog.getByRole("alert")).toHaveText(copy.ownsPaths);
      await expect(dialog).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(layla).toContainText(copy.trainer);
    });
  });

  test("the admin's own Admin box is disabled with its reason", async ({
    page,
    lang,
  }) => {
    const copy = ROLES[lang];
    await page.goto("/admin/users");
    await showEveryAccount(page, COPY[lang].more);
    await rowsOf(page)
      .filter({ hasText: "muna@" })
      .getByRole("button", { name: /.+/ })
      .click();
    const dialog = page.getByRole("dialog", { name: copy.title });
    await expect(
      dialog.getByRole("checkbox", { name: copy.admin }),
    ).toBeDisabled();
    await expect(dialog).toContainText(copy.ownAdmin);
  });

  test("another admin's Admin box stays enabled, so an admin can revoke them", async ({
    page,
    lang,
  }) => {
    const copy = ROLES[lang];
    await page.goto("/admin/users");
    await showEveryAccount(page, COPY[lang].more);
    const ahmad = rowsOf(page).filter({ hasText: "ahmad@" });
    const opener = ahmad.getByRole("button", { name: /.+/ });
    const dialog = page.getByRole("dialog", { name: copy.title });
    const save = dialog.getByRole("button", { name: copy.save, exact: true });
    const adminBox = dialog.getByRole("checkbox", { name: copy.admin });

    await opener.click();
    await adminBox.check();
    await save.click();
    await expect(dialog).toBeHidden();
    await expect(ahmad).toContainText(copy.admin);

    await opener.click();
    await expect(adminBox).toBeEnabled();
    await expect(dialog).not.toContainText(copy.ownAdmin);
    await adminBox.uncheck();
    await save.click();
    await expect(dialog).toBeHidden();
    await expect(ahmad).not.toContainText(copy.admin);
  });

  test("a phone has no horizontal page scroll", async ({ page, lang }) => {
    await page.setViewportSize(PHONE);
    await page.goto("/admin/users");
    await showEveryAccount(page, COPY[lang].more);
    await expect(seededRowsOf(page)).toHaveCount(7);
    await expectNoHorizontalScroll(page);
  });
});

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard and no request to the directory`, async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route(API, (route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/admin/users");
    await expect(
      page.getByRole("heading", {
        name: email ? copy.noAccessTitle : copy.signInTitle,
      }),
    ).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(0);
    expect(requested).toBe(false);
  });
}
