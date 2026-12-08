/**
 * Journeys of the admin Paths and owners screen (admin-content feature path-owners, A03), in Arabic
 * and English. Every write is answered inside the test (the owner, review and take-down changes
 * and the new path), so the seeded paths, owners and catalogue other specs assert stay as they are.
 */
import type { Page, Route } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COVER = "https://picsum.photos/seed/new-path/640/360";

const COPY = {
  ar: {
    title: "المسارات والمالكون · تدريج",
    heading: "المسارات والمالكون",
    newPath: "+ مسار جديد",
    editor: (title: string) => `افتح المحرّر: ${title}`,
    change: (title: string) => `تغيير المالك: ${title}`,
    review: (title: string) => `حدّد موعد المراجعة: ${title}`,
    assign: (title: string) => `عيّن مالكاً: ${title}`,
    late: "تأخّرت 19 يوماً",
    settings: (title: string) => `الإعدادات: ${title}`,
    ownerDialog: (title: string) => `المالك: ${title}`,
    goLiveTitle: "ما يلزم للنشر",
    ready: "جاهز للنشر",
    suggested: "مقترح",
    noTopics: "لا مواضيع في المسار بعد.",
    fixOwner: (title: string) => `عيّن مالكاً للنشر: ${title}`,
    fixAudience: (title: string) => `حدّد الفئة: ${title}`,
    fixHours: (title: string) => `حدّد الساعات: ${title}`,
    audience: "الفئة المستهدفة",
    essentials: "الأساسيات (ساعات)",
    practitioner: "الممارس (ساعات)",
    mastery: "الإتقان (ساعات)",
    openSettings: (title: string) => `افتح الإعدادات للنشر: ${title}`,
    dialog: (title: string) => `إعدادات: ${title}`,
    owner: "المالك",
    backup: "المالك الاحتياطي",
    status: "الحالة",
    reviewedOn: "تمّت المراجعة في",
    save: "احفظ التغييرات",
    saved: (title: string) => `تم الحفظ: ${title}`,
    backupSame: "يجب أن يكون المالك الاحتياطي مدرّباً آخر.",
    draft: "مسودة",
    confirmRequired: "أكّد أنك تريد إخفاء هذا المسار.",
    confirmLabel: /^أفهم أن الطلاب/,
    notReady: "لا يمكن نشر هذا المسار بعد. الناقص: مالك، ساعات.",
    createTitle: "مسار جديد",
    createSave: "أنشئ مسودة",
    coverLabel: "رابط صورة الغلاف (https)",
    coverClear: "امسح رابط الغلاف",
    coverInvalid: "استخدم رابط https لصورة على مضيف مسموح.",
    titleAr: "العنوان بالعربية",
    titleEn: "العنوان بالإنجليزية",
    summaryAr: "الملخّص بالعربية",
    summaryEn: "الملخّص بالإنجليزية",
    field: "المجال",
    required: "هذا الحقل مطلوب.",
    created: "أُنشئت المسودة. عيّن مالكاً عندما تكون جاهزة.",
    errorTitle: "تعذّر تحميل المسارات",
    emptyTitle: "لا مسارات بعد",
    retry: "أعد المحاولة",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
  },
  en: {
    title: "Paths and owners · Tadrij",
    heading: "Paths and owners",
    newPath: "+ New path",
    editor: (title: string) => `Open editor: ${title}`,
    change: (title: string) => `Change owner: ${title}`,
    review: (title: string) => `Set review date: ${title}`,
    assign: (title: string) => `Assign owner: ${title}`,
    late: "19 days late",
    settings: (title: string) => `Settings: ${title}`,
    ownerDialog: (title: string) => `Owner: ${title}`,
    goLiveTitle: "Needs to go live",
    ready: "Ready to go live",
    suggested: "Suggested",
    noTopics: "The path has no topics yet.",
    fixOwner: (title: string) => `Assign owner to go live: ${title}`,
    fixAudience: (title: string) => `Set audience: ${title}`,
    fixHours: (title: string) => `Set hours: ${title}`,
    audience: "Audience",
    essentials: "Essentials (hours)",
    practitioner: "Practitioner (hours)",
    mastery: "Mastery (hours)",
    openSettings: (title: string) => `Open settings to go live: ${title}`,
    dialog: (title: string) => `Settings: ${title}`,
    owner: "Owner",
    backup: "Backup owner",
    status: "Status",
    reviewedOn: "Review took place on",
    save: "Save changes",
    saved: (title: string) => `Saved: ${title}`,
    backupSame: "The backup must be a different trainer.",
    draft: "Draft",
    confirmRequired: "Confirm that you want to take this path down.",
    confirmLabel: /^I understand that students/,
    notReady: "This path cannot be live yet. Missing: an owner, hours.",
    createTitle: "New path",
    createSave: "Create draft",
    coverLabel: "Cover image link (https)",
    coverClear: "Clear cover link",
    coverInvalid: "Use an https link to an image on an allowed host.",
    titleAr: "Title in Arabic",
    titleEn: "Title in English",
    summaryAr: "Summary in Arabic",
    summaryEn: "Summary in English",
    field: "Field",
    required: "This field is required.",
    created: "Draft created. Assign an owner when it is ready.",
    errorTitle: "Paths could not load",
    emptyTitle: "No paths yet",
    retry: "Try again",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
  },
} as const;

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const LIST = "**/api/admin/paths?*";

interface Trainer {
  slug: string;
  name: { ar: string; en: string };
  has_account: boolean;
}
interface PathRow {
  cover_url: string | null;
  slug: string;
  title: { ar: string; en: string };
  status: "draft" | "coming_soon" | "live";
  field: { slug: string; name: { ar: string; en: string } };
  owner: Trainer | null;
  backup_owner: Trainer | null;
  audience: string | null;
  hours: { essentials: number; practitioner: number; mastery: number } | null;
  last_reviewed_on: string | null;
  review_overdue: boolean;
  review_overdue_days: number | null;
  students: number;
  topics: number;
  go_live: { ready: boolean; missing: ("owner" | "audience" | "hours")[]; advice: string[] };
}
interface PathPage {
  items: PathRow[];
  total: number;
  limit: number;
  offset: number;
}

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function seededPaths(page: Page): Promise<PathRow[]> {
  return ((await (await page.request.get("/api/admin/paths?limit=50")).json()) as PathPage).items;
}

function row(rows: PathRow[], slug: string): PathRow {
  const found = rows.find((item) => item.slug === slug);
  if (!found) throw new Error(`the seed should hold ${slug}`);
  return found;
}

/** What the intercepted API remembers: the rows the list serves and the PATCH bodies sent. */
interface MockedPaths {
  rows: PathRow[];
  bodies: Record<string, unknown>[];
}

/**
 * Serves the list from `rows` and answers PATCHes with `apply`, so the page sees its own change
 * after the refetch while the database stays as seeded.
 */
async function mockPaths(page: Page, rows: PathRow[], apply: (current: PathRow, body: Record<string, unknown>) => PathRow): Promise<MockedPaths> {
  const state: MockedPaths = { rows: [...rows], bodies: [] };
  await page.route(LIST, (route: Route) =>
    route.fulfill({ json: { items: state.rows, total: state.rows.length, limit: 20, offset: 0 } }),
  );
  await page.route("**/api/admin/paths/*", (route: Route) => {
    if (route.request().method() !== "PATCH") return route.fallback();
    const slug = new URL(route.request().url()).pathname.split("/").at(-1);
    const body = route.request().postDataJSON() as Record<string, unknown>;
    state.bodies.push(body);
    const updated = apply(state.rows.find((item) => item.slug === slug) as PathRow, body);
    state.rows = state.rows.map((item) => (item.slug === slug ? updated : item));
    return route.fulfill({ json: updated });
  });
  return state;
}

/** The seed has no late review, so data-analysis is shown as the design has it: last reviewed 3 July, 19 days late. */
function withLateDataAnalysis(rows: PathRow[]): PathRow[] {
  return rows.map((item) =>
    item.slug === "data-analysis" ? { ...item, last_reviewed_on: "2026-07-03", review_overdue: true, review_overdue_days: 19 } : item,
  );
}

test("the list matches the seed, the three actions are named, the owner change sends only the owner, Escape returns focus", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const rows = await seededPaths(page);
  const web = row(rows, "web-development");
  const data = row(withLateDataAnalysis(rows), "data-analysis");
  const other = ((await (await page.request.get("/api/admin/paths/owner-options?limit=100")).json()) as { items: Trainer[] }).items.find(
    (option) => option.slug !== web.owner?.slug && option.slug !== web.backup_owner?.slug,
  ) as Trainer;
  const mocked = await mockPaths(page, withLateDataAnalysis(rows), (current, body) => ({ ...current, owner: body.owner === other.slug ? other : current.owner }));

  await page.goto("/admin/paths");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1, name: copy.heading })).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(rows.length);
  const webCard = page.getByRole("article", { name: new RegExp(web.title[lang]) });
  await expect(webCard).toContainText(web.owner?.name[lang] ?? "");
  await expect(webCard).toContainText(web.backup_owner?.name[lang] ?? "");
  await expect(webCard.getByRole("link", { name: copy.editor(web.title[lang]) })).toHaveAttribute("href", inLanguage("/owner/editor?path=web-development"));
  const dataCard = page.getByRole("article", { name: new RegExp(data.title[lang]) });
  await expect(dataCard).toContainText(copy.late);
  await expect(dataCard.getByRole("button", { name: copy.review(data.title[lang]) })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await expect(webCard.getByRole("button", { name: copy.settings(web.title[lang]) })).toBeVisible();
  await expect(webCard.getByRole("button", { name: copy.review(web.title[lang]) })).toHaveCount(0);
  await expect(webCard.getByText(copy.goLiveTitle)).toHaveCount(0);
  const opener = webCard.getByRole("button", { name: copy.change(web.title[lang]) });
  await opener.click();
  const dialog = page.getByRole("dialog", { name: copy.ownerDialog(web.title[lang]) });
  await expect(dialog.getByLabel(copy.owner, { exact: true })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();
  await opener.click();
  await expectNoSeriousA11yViolations(page);
  await page.keyboard.press("Escape");
  await webCard.getByRole("button", { name: copy.settings(web.title[lang]) }).click();
  const settings = page.getByRole("dialog", { name: copy.dialog(web.title[lang]) });
  await expect(settings.getByLabel(copy.owner, { exact: true })).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
  await page.keyboard.press("Escape");
  await expect(settings).toBeHidden();

  await opener.click();
  await dialog.getByLabel(copy.backup).selectOption(web.owner?.slug ?? "");
  await dialog.getByRole("button", { name: copy.save }).click();
  await expect(dialog.getByText(copy.backupSame)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await dialog.getByLabel(copy.backup).selectOption(web.backup_owner?.slug ?? "");
  await dialog.getByLabel(copy.owner, { exact: true }).selectOption(other.slug);
  await dialog.getByRole("button", { name: copy.save }).click();
  await expect(dialog).toBeHidden();
  expect(mocked.bodies).toEqual([{ owner: other.slug }]);
  await expect(page.getByText(copy.saved(web.title[lang]))).toBeVisible();
  await expect(webCard).toContainText(other.name[lang]);
});

test("the real list parses: one card per seeded path with owner, backup and the no sign-in marker", async ({ page, lang }: { page: Page; lang: Language }) => {
  if (lang !== "en") test.skip(true, "the real-list read is language independent; English is enough");
  await signInAs(page, "muna@tadrij.example");
  const rows = await seededPaths(page);
  const withoutSignIn = rows.filter((item) => [item.owner, item.backup_owner].some((person) => person && !person.has_account));
  expect(withoutSignIn.length, "the seed holds a trainer without a sign-in").toBeGreaterThan(0);
  await page.goto("/admin/paths");
  await expect(page.getByRole("article")).toHaveCount(rows.length);
  for (const item of rows) {
    const card = page.getByRole("article", { name: item.title.en, exact: true });
    await expect(card).toContainText(item.owner?.name.en ?? "Not set");
    if (item.backup_owner) await expect(card).toContainText(item.backup_owner.name.en);
    const noSignIn = [item.owner, item.backup_owner].filter((person) => person && !person.has_account).length;
    await expect(card.getByText("no sign-in yet")).toHaveCount(noSignIn);
  }
});

test("Set review date opens on the date, starting at today, and sends only the review", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const rows = withLateDataAnalysis(await seededPaths(page));
  const data = row(rows, "data-analysis");
  const mocked = await mockPaths(page, rows, (current, body) => ({
    ...current,
    last_reviewed_on: body.reviewed_on as string,
    review_overdue: false,
    review_overdue_days: null,
  }));
  await page.goto("/admin/paths");
  await page.getByRole("button", { name: copy.review(data.title[lang]) }).click();
  const dialog = page.getByRole("dialog");
  const date = dialog.getByLabel(copy.reviewedOn);
  await expect(date).toBeFocused();
  await expect(date).toHaveValue(/^\d{4}-\d{2}-\d{2}$/);
  await dialog.getByRole("button", { name: copy.save }).click();
  await expect(dialog).toBeHidden();
  expect(mocked.bodies).toHaveLength(1);
  expect(Object.keys(mocked.bodies[0] ?? {})).toEqual(["reviewed_on"]);
  await expect(page.getByRole("article", { name: new RegExp(data.title[lang]) })).not.toContainText(copy.late);
});

test("taking a live path down asks for confirmation first", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const rows = await seededPaths(page);
  const web = row(rows, "web-development");
  const mocked = await mockPaths(page, rows, (current, body) => ({ ...current, status: body.status as PathRow["status"] }));
  await page.goto("/admin/paths");
  await page.getByRole("button", { name: copy.settings(web.title[lang]) }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel(copy.status).selectOption("draft");
  await dialog.getByRole("button", { name: copy.save }).click();
  await expect(dialog.getByText(copy.confirmRequired)).toBeVisible();
  expect(mocked.bodies).toHaveLength(0);
  await expectNoSeriousA11yViolations(page);
  await dialog.getByLabel(copy.confirmLabel).check();
  await dialog.getByRole("button", { name: copy.save }).click();
  await expect(dialog).toBeHidden();
  expect(mocked.bodies).toEqual([{ status: "draft" }]);
  await expect(page.getByRole("article", { name: new RegExp(web.title[lang]) })).toContainText(copy.draft);
});

test("the checklist fixes owner, audience and hours until ready, then Settings sets Live", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const rows = await seededPaths(page);
  const draft: PathRow = {
    ...row(rows, "data-analysis"),
    status: "draft",
    owner: null,
    backup_owner: null,
    audience: null,
    hours: null,
    last_reviewed_on: null,
    review_overdue: false,
    review_overdue_days: null,
    go_live: { ready: false, missing: ["owner", "audience", "hours"], advice: ["no_topics", "not_reviewed"] },
  };
  const trainer = row(rows, "web-development").owner as Trainer;
  const title = draft.title[lang];
  const mocked = await mockPaths(page, [draft], (current, body) => {
    const next = { ...current, ...(body.owner ? { owner: trainer } : {}), ...(body.audience ? { audience: body.audience as string } : {}), ...(body.hours ? { hours: body.hours as PathRow["hours"] } : {}), ...(body.status ? { status: body.status as PathRow["status"] } : {}) };
    const missing = (["owner", "audience", "hours"] as const).filter((item) => next[item] === null);
    return { ...next, go_live: { ready: missing.length === 0, missing, advice: current.go_live.advice } };
  });
  await page.goto("/admin/paths");
  const card = page.getByRole("article", { name: new RegExp(title) });
  await expect(card.getByText(copy.goLiveTitle)).toBeVisible();
  await expect(card.getByText(copy.suggested)).toBeVisible();
  await expect(card.getByText(copy.noTopics)).toBeVisible();
  await expect(card.getByRole("button", { name: copy.review(title) })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await card.getByRole("button", { name: copy.fixOwner(title) }).click();
  const ownerDialog = page.getByRole("dialog", { name: copy.ownerDialog(title) });
  await ownerDialog.getByLabel(copy.owner, { exact: true }).selectOption(trainer.slug);
  await ownerDialog.getByRole("button", { name: copy.save }).click();
  await expect(ownerDialog).toBeHidden();
  await expect(card.getByRole("button", { name: copy.fixOwner(title) })).toHaveCount(0);

  await card.getByRole("button", { name: copy.fixAudience(title) }).click();
  const settings = page.getByRole("dialog", { name: copy.dialog(title) });
  await expect(settings.getByLabel(copy.audience)).toBeFocused();
  await settings.getByLabel(copy.audience).selectOption("beginner");
  await settings.getByRole("button", { name: copy.save }).click();
  await expect(settings).toBeHidden();

  await card.getByRole("button", { name: copy.fixHours(title) }).click();
  await expect(settings.getByLabel(copy.essentials)).toBeFocused();
  await settings.getByLabel(copy.essentials).fill("5");
  await settings.getByLabel(copy.practitioner).fill("10");
  await settings.getByLabel(copy.mastery).fill("20");
  await settings.getByRole("button", { name: copy.save }).click();
  await expect(settings).toBeHidden();

  await expect(card.getByText(copy.ready)).toBeVisible();
  expect(mocked.bodies).toEqual([{ owner: trainer.slug }, { audience: "beginner" }, { hours: { essentials: 5, practitioner: 10, mastery: 20 } }]);
  await card.getByRole("button", { name: copy.openSettings(title) }).click();
  await settings.getByLabel(copy.status).selectOption("live");
  await expectNoSeriousA11yViolations(page);
  await settings.getByRole("button", { name: copy.save }).click();
  await expect(settings).toBeHidden();
  expect(mocked.bodies.at(-1)).toEqual({ status: "live" });
  await expect(card.getByText(copy.ready)).toHaveCount(0);
});

test("create checks both languages, then shows the new draft focused", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const rows = await seededPaths(page);
  const created: PathRow = {
    slug: "new-path",
    title: { ar: "مسار جديد للاختبار", en: "Brand new path" },
    status: "draft",
    cover_url: COVER,
    field: rows[0]?.field as PathRow["field"],
    owner: null,
    backup_owner: null,
    audience: null,
    hours: null,
    last_reviewed_on: null,
    review_overdue: false,
    review_overdue_days: null,
    students: 0,
    topics: 0,
    go_live: { ready: false, missing: ["owner", "audience", "hours"], advice: ["no_topics", "not_reviewed"] },
  };
  let sent: Record<string, unknown> | null = null;
  await page.route("**/api/admin/paths", (route: Route) => {
    if (route.request().method() !== "POST") return route.fallback();
    sent = route.request().postDataJSON() as Record<string, unknown>;
    return route.fulfill({ status: 201, json: created });
  });
  await page.route(LIST, (route: Route) =>
    route.fulfill({ json: { items: sent ? [...rows, created] : rows, total: rows.length + (sent ? 1 : 0), limit: 20, offset: 0 } }),
  );
  await page.goto("/admin/paths");
  await page.getByRole("button", { name: copy.newPath }).click();
  const dialog = page.getByRole("dialog", { name: copy.createTitle });
  await dialog.getByRole("button", { name: copy.createSave }).click();
  await expect(dialog.getByText(copy.required)).toHaveCount(4);
  await expect(dialog.getByText(lang === "ar" ? "اختر مجالاً." : "Choose a field.")).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await dialog.getByLabel(copy.titleAr).fill(created.title.ar);
  await dialog.getByLabel(copy.titleEn).fill(created.title.en);
  await dialog.getByLabel(copy.summaryAr).fill("وصف");
  await dialog.getByLabel(copy.summaryEn).fill("About");
  await dialog.getByLabel(copy.field, { exact: true }).selectOption(created.field.slug);
  const cover = dialog.getByLabel(copy.coverLabel);
  await cover.fill("http://insecure.example/cover.png");
  await dialog.getByRole("button", { name: copy.createSave }).click();
  await expect(dialog.getByText(copy.coverInvalid)).toBeVisible();
  await dialog.getByRole("button", { name: copy.coverClear }).click();
  await expect(cover).toHaveValue("");
  await cover.fill(COVER);
  await dialog.getByRole("button", { name: copy.createSave }).click();
  await expect(dialog).toBeHidden();
  expect(sent).toEqual({ title: created.title, summary: { ar: "وصف", en: "About" }, cover_url: COVER, field: created.field.slug });
  await expect(page.getByText(copy.created)).toBeVisible();
  const card = page.getByRole("article", { name: created.title[lang] });
  await expect(card).toBeFocused();
  await expect(card.getByRole("button", { name: copy.assign(created.title[lang]) })).toBeVisible();
});

test.describe("failures", () => {
  test.use({ expectedConsoleErrors: [/status of (409|500)/] });

  test("a live path missing things lists them from the server", async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    const web = row(await seededPaths(page), "web-development");
    await page.route(`**/api/admin/paths/${web.slug}`, (route: Route) =>
      route.request().method() === "PATCH"
        ? route.fulfill({ status: 409, json: { code: "path_incomplete", message: "x", fields: { owner: "x", hours: "x" } } })
        : route.fallback(),
    );
    await page.goto("/admin/paths");
    await page.getByRole("button", { name: copy.settings(web.title[lang]) }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(copy.mastery).fill("1999");
    await dialog.getByRole("button", { name: copy.save }).click();
    await expect(dialog.getByText(copy.notReady)).toBeVisible();
  });

  test("empty and error with retry", async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    let failing = true;
    await page.route(LIST, (route: Route) =>
      failing
        ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } })
        : route.fulfill({ json: { items: [], total: 0, limit: 20, offset: 0 } }),
    );
    await page.goto("/admin/paths");
    await expect(page.getByRole("heading", { name: copy.errorTitle })).toBeVisible();
    failing = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("heading", { name: copy.emptyTitle })).toBeVisible();
  });
});

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard and no request to the paths`, async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route("**/api/admin/paths*", (route: Route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/admin/paths");
    await expect(page.getByRole("heading", { name: email ? copy.noAccessTitle : copy.signInTitle })).toBeVisible();
    expect(requested).toBe(false);
  });
}
