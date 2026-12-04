/** Journeys of the path students page (owner-overview feature path-students, screen O02) in Arabic and English, as the seeded owner Layla. Read only: nothing here changes the seed. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    title: "طلاب المسار · تدريج",
    heading: "طلاب المسار",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    groups: "مجموعات الطلاب",
    groupNames: ["قد يتوقّفون", "نشطون", "جدد", "الكل"],
    search: "ابحث بالاسم",
    headers: ["الطالب", "آخر ما أنهاه", "العمق المستهدف", "التقدّم", "آخر نشاط"],
    empty: "لا أحد بهذا الاسم في هذه المجموعة. جرّب مجموعة أخرى.",
    panel: "الطالب المحدّد",
    notFound: "هذا الطالب ليس على هذا المسار.",
    depth: /العمق المستهدف \d من 3/,
    pager: "صفحات الطلاب",
    showing: (shown: number, total: number) => `عرض 1 إلى ${shown} من ${total}`,
    noStudents: "لا طلاب بعد",
    errorTitle: "تعذّر تحميل الطلاب",
    retry: "أعد المحاولة",
    stops: "محطات المسار",
    weeks: /نشِط في \d+ من 8 أسابيع/,
  },
  en: {
    title: "Path students · Tadrij",
    heading: "Path students",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    groups: "Student groups",
    groupNames: ["May stop", "Active", "New", "All"],
    search: "Search by name",
    headers: ["Student", "Last finished", "Target depth", "Progress", "Last activity"],
    empty: "Nobody with this name in this group. Try another group.",
    panel: "Selected student",
    notFound: "This student is not on this path.",
    depth: /Target depth \d of 3/,
    pager: "Pages of students",
    showing: (shown: number, total: number) => `Showing 1 to ${shown} of ${total}`,
    noStudents: "No students yet",
    errorTitle: "The students could not load",
    retry: "Try again",
    stops: "Stops of the path",
    weeks: /Active in \d+ of 8 weeks/,
  },
} as const;

const PHONE = { width: 390, height: 844 };
const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const PATH = "web-development";
const LIST_API = "**/api/owner/paths/*/students?*";

interface Row {
  student_id: number;
  name: string;
  flag: string;
}
interface StudentsBody {
  items: Row[];
  total: number;
  counts: { risk: number; active: number; new: number; all: number };
}

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function settle(page: Page): Promise<void> {
  await page.evaluate(() =>
    Promise.all(
      document
        .getAnimations()
        .filter((animation) => animation.effect?.getComputedTiming().iterations !== Infinity)
        .map((animation) => animation.finished),
    ),
  );
}

async function studentsOf(page: Page, query = ""): Promise<StudentsBody> {
  const response = await page.request.get(`/api/owner/paths/${PATH}/students?limit=20${query}`);
  expect(response.status()).toBe(200);
  return (await response.json()) as StudentsBody;
}

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard on /owner/students and no request to the students`, async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route("**/api/owner/paths/**", (route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/owner/students");
    await expect(page.getByRole("heading", { name: email ? copy.noAccessTitle : copy.signInTitle })).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(0);
    expect(requested).toBe(false);
  });
}

test.describe("as the seeded owner Layla", () => {
  test.beforeEach(async ({ page }) => {
    await signInAs(page, "layla@tadrij.example");
  });

  test("the page shows the groups with their counts, the table with real headers and the first student's panel", async ({ page, lang }) => {
    const copy = COPY[lang];
    const body = await studentsOf(page);
    expect(body.items.length).toBeGreaterThan(1);
    await page.goto("/owner/students");
    await expect(page).toHaveTitle(copy.title);
    await expect(page.locator("html")).toHaveAttribute("dir", lang === "ar" ? "rtl" : "ltr");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.heading);
    await expect(page.getByRole("complementary").first().locator("[aria-current='page']")).toHaveAttribute("href", inLanguage("/owner/students"));

    const tiles = page.getByRole("group", { name: copy.groups }).getByRole("button");
    await expect(tiles).toHaveCount(4);
    const counts = [body.counts.risk, body.counts.active, body.counts.new, body.counts.all];
    for (const [index, name] of copy.groupNames.entries()) {
      await expect(tiles.nth(index)).toContainText(name);
      await expect(tiles.nth(index)).toContainText(String(counts[index]));
    }
    await expect(tiles.nth(3)).toHaveAttribute("aria-pressed", "true");

    await expect(page.getByRole("columnheader")).toHaveText([...copy.headers]);
    await expect(page.getByRole("row")).toHaveCount(body.items.length + 1);
    await expect(page.getByRole("img", { name: copy.depth }).first()).toBeVisible();
    await expect(page.getByText(copy.showing(body.items.length, body.total))).toBeVisible();
    const next = page.getByRole("button", { name: /^(Next|التالي)$/ });
    if (body.total > body.items.length) await expect(next).toBeEnabled();
    else await expect(next).toBeDisabled();

    const panel = page.getByRole("complementary", { name: copy.panel });
    const first = body.items[0];
    await expect(panel.getByRole("heading", { level: 2 })).toHaveText(first?.name ?? "");
    await expect(panel.getByRole("list", { name: copy.stops })).toBeVisible();
    await expect(panel.getByText(copy.weeks)).toBeVisible();
    await expect(page.getByText(/\[.*\]|nudge|export|صدّر/i)).toHaveCount(0);
    await settle(page);
    await expectNoSeriousA11yViolations(page);
  });

  test("a group tile writes ?group= and shows that group; the whole cohort is the default", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/owner/students");
    const tiles = page.getByRole("group", { name: copy.groups }).getByRole("button");
    const risk = await studentsOf(page, "&group=risk");
    await tiles.nth(0).click();
    await expect(page).toHaveURL(/[?&]group=risk/);
    await expect(tiles.nth(0)).toHaveAttribute("aria-pressed", "true");
    if (risk.total > 0) await expect(page.getByRole("row")).toHaveCount(risk.items.length + 1);
    else await expect(page.getByText(copy.empty)).toBeVisible();
    await tiles.nth(3).click();
    await expect(page).not.toHaveURL(/group=/);
    await page.reload();
    await expect(tiles.nth(3)).toHaveAttribute("aria-pressed", "true");
  });

  test("the search filters by name after a pause and writes ?q=; a name nobody has shows the empty message", async ({ page, lang }) => {
    const copy = COPY[lang];
    const body = await studentsOf(page);
    const target = body.items[0];
    expect(target).toBeDefined();
    const word = (target?.name ?? "").split(" ")[0] ?? "";
    await page.goto("/owner/students");
    const box = page.getByRole("searchbox", { name: copy.search });
    await box.fill(word);
    await expect(page).toHaveURL(/[?&]q=/);
    const found = await studentsOf(page, `&q=${encodeURIComponent(word)}`);
    await expect(page.getByRole("row")).toHaveCount(found.items.length + 1);
    await box.fill("zzzzqx");
    await expect(page.getByText(copy.empty)).toBeVisible();
    await settle(page);
    await expectNoSeriousA11yViolations(page);
    await box.fill("");
    await expect(page).not.toHaveURL(/q=/);
    await expect(page.getByRole("row")).toHaveCount(body.items.length + 1);
  });

  test("a row opens its student by click and by keyboard, and ?student= keeps the choice", async ({ page, lang }) => {
    const copy = COPY[lang];
    const body = await studentsOf(page);
    const [, second, third] = body.items;
    expect(second).toBeDefined();
    await page.goto("/owner/students");
    const panel = page.getByRole("complementary", { name: copy.panel });
    await page.getByRole("button", { name: new RegExp(second?.name ?? "") }).click();
    await expect(page).toHaveURL(new RegExp(`[?&]student=${second?.student_id ?? 0}`));
    await expect(panel.getByRole("heading", { level: 2 })).toHaveText(second?.name ?? "");
    if (third) {
      const button = page.getByRole("button", { name: new RegExp(third.name) });
      await button.focus();
      await page.keyboard.press("Enter");
      await expect(panel.getByRole("heading", { level: 2 })).toHaveText(third.name);
      await expect(button).toHaveAttribute("aria-current", "true");
    }
    await page.reload();
    await expect(panel.getByRole("heading", { level: 2 })).toHaveText(third?.name ?? second?.name ?? "");
  });

  test("coming from the overview with ?group=risk&student=<id> opens that group and that student", async ({ page, lang }) => {
    const copy = COPY[lang];
    const risk = await studentsOf(page, "&group=risk");
    const picked = risk.items[risk.items.length - 1];
    expect(picked).toBeDefined();
    await page.goto(`/owner/students?path=${PATH}&group=risk&student=${picked?.student_id ?? 0}`);
    await expect(page.getByRole("group", { name: copy.groups }).getByRole("button").nth(0)).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("complementary", { name: copy.panel }).getByRole("heading", { level: 2 })).toHaveText(picked?.name ?? "");
  });

  test.describe("a student of another path or a bad id", () => {
    test.use({ expectedConsoleErrors: [/status of 404/] });

    test("shows the panel's not-found message and the table stays usable", async ({ page, lang }) => {
      const copy = COPY[lang];
      const panel = page.getByRole("complementary", { name: copy.panel });
      await page.goto(`/owner/students?path=${PATH}&student=999999`);
      await expect(panel.getByText(copy.notFound)).toBeVisible();
      await expect(page.getByRole("table")).toBeVisible();
      await page.goto(`/owner/students?path=${PATH}&student=abc`);
      await expect(panel.getByRole("heading", { level: 2 })).toBeVisible();
    });
  });

  test("nobody on the path shows the no-students state", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.route(LIST_API, async (route) => {
      const response = await route.fetch();
      const body = (await response.json()) as StudentsBody;
      await route.fulfill({ response, json: { ...body, items: [], total: 0, counts: { risk: 0, active: 0, new: 0, all: 0 } } });
    });
    await page.goto("/owner/students");
    await expect(page.getByRole("heading", { name: copy.noStudents })).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(0);
    await settle(page);
    await expectNoSeriousA11yViolations(page);
  });

  test.describe("when the students cannot load", () => {
    test.use({ expectedConsoleErrors: [/status of 500/] });

    test("the error offers a retry that loads them", async ({ page, lang }) => {
      const copy = COPY[lang];
      let fail = true;
      await page.route(LIST_API, (route) =>
        fail ? route.fulfill({ status: 500, json: { code: "server_error", message: "x", fields: {} } }) : route.continue(),
      );
      await page.goto("/owner/students");
      await expect(page.getByRole("heading", { name: copy.errorTitle })).toBeVisible();
      fail = false;
      await page.getByRole("button", { name: copy.retry }).click();
      await expect(page.getByRole("table")).toBeVisible();
    });
  });

  test("a phone has no horizontal page scroll; the table scrolls inside its box and the panel sits below it", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.setViewportSize(PHONE);
    await page.goto("/owner/students");
    await expect(page.getByRole("table")).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
    const table = await page.getByRole("table").boundingBox();
    const panel = await page.getByRole("complementary", { name: copy.panel }).boundingBox();
    expect(panel && table && panel.y >= table.y + table.height - 1).toBe(true);
  });
});
