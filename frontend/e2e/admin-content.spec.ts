/**
 * Journeys of the admin Courses and live sessions screen (admin-content feature course-approval, A04),
 * in Arabic and English. Approving or sending back a course is irreversible, so those POSTs are
 * answered in the test and the seeded courses stay waiting for the other specs.
 */
import type { Page, Route } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    title: "الدورات والجلسات · تدريج",
    heading: "الدورات والجلسات",
    tabCourses: "الدورات (2 بانتظارك)",
    tabLives: "الجلسات المباشرة",
    waitingChip: "بانتظار الموافقة",
    published: "منشورة",
    approve: (title: string) => `وافق وانشر: ${title}`,
    changes: (title: string) => `اطلب تعديلات: ${title}`,
    dialog: (title: string) => `اطلب تعديلات: ${title}`,
    note: "ماذا يجب أن يغيّر المدرّب؟",
    required: "اكتب ملاحظة للمدرّب.",
    send: "أعدها إلى المسودة",
    approvedToast: "نُشرت: يراها الطلاب الآن",
    sentBackToast: "أُعيدت إلى المدرّب كمسودة",
    sentBack: "أُعيدت بملاحظة:",
    details: "تفاصيل",
    view: "عرض",
    errorTitle: "تعذّر تحميل الدورات",
    retry: "أعد المحاولة",
    emptyTitle: "لا دورات بانتظارك",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
  },
  en: {
    title: "Courses and live sessions · Tadrij",
    heading: "Courses and live sessions",
    tabCourses: "Courses (2 waiting)",
    tabLives: "Live sessions",
    waitingChip: "Waiting for approval",
    published: "Published",
    approve: (title: string) => `Approve and publish: ${title}`,
    changes: (title: string) => `Ask for changes: ${title}`,
    dialog: (title: string) => `Ask for changes: ${title}`,
    note: "What should the trainer change?",
    required: "Write a note for the trainer.",
    send: "Send back to draft",
    approvedToast: "Published: students can see it now",
    sentBackToast: "Sent back to the trainer as a draft",
    sentBack: "Sent back:",
    details: "Details",
    view: "View",
    errorTitle: "Courses could not load",
    retry: "Try again",
    emptyTitle: "No courses waiting",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
  },
} as const;

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const COURSES = "**/api/admin/courses?*";

interface CourseRow {
  slug: string;
  status: string;
  title: { ar: string; en: string };
  review_note: string | null;
}
interface CoursePage {
  items: CourseRow[];
}

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function waitingCourses(page: Page): Promise<CourseRow[]> {
  const list = (await (await page.request.get("/api/admin/courses?status=in_review&limit=5")).json()) as CoursePage;
  if (list.items.length < 2) throw new Error("the seed should hold two courses waiting for approval");
  return list.items;
}

async function waitingCourse(page: Page): Promise<CourseRow> {
  return (await waitingCourses(page))[0] as CourseRow;
}

/** The waiting course a decision URL names, so an intercepted answer updates the right row. */
function named(courses: CourseRow[], route: Route): CourseRow {
  const slug = new URL(route.request().url()).pathname.split("/").at(-2);
  return courses.find((course) => course.slug === slug) ?? (courses[0] as CourseRow);
}

test("tabs, approve and ask-for-changes validation", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const courses = await waitingCourses(page);
  const title = (courses[0] as CourseRow).title[lang];
  await page.route("**/api/admin/courses/*/approve", (route: Route) =>
    route.fulfill({ json: { ...named(courses, route), status: "published" } }),
  );
  await page.route("**/api/admin/courses/*/request-changes", (route: Route) =>
    route.fulfill({
      json: { ...named(courses, route), status: "draft", review_note: route.request().postDataJSON().note },
    }),
  );

  await page.goto("/admin/content");
  await expect(page).toHaveTitle(copy.title);
  await expect(page.getByRole("heading", { level: 1, name: copy.heading })).toBeVisible();
  await expect(page.getByRole("tab", { name: copy.tabCourses })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText(copy.waitingChip, { exact: true })).toHaveCount(2);
  await expectNoSeriousA11yViolations(page);

  // ask for changes: empty note is refused in the browser, then the note is sent
  await page.getByRole("button", { name: copy.changes(title) }).click();
  const dialog = page.getByRole("dialog", { name: copy.dialog(title) });
  await dialog.getByRole("button", { name: copy.send }).click();
  await expect(dialog.getByText(copy.required)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await dialog.getByLabel(copy.note).fill("Please add subtitles to lesson 2.");
  await dialog.getByRole("button", { name: copy.send }).click();
  await expect(dialog).toBeHidden();
  await expect(page.getByText(copy.sentBackToast)).toBeVisible();
  await expect(page.getByText("Please add subtitles to lesson 2.")).toBeVisible();
  await expect(page.getByText(copy.sentBack)).toBeVisible();
  await expect(page.getByRole("tab", { name: lang === "en" ? "Courses (1 waiting)" : "الدورات (1 بانتظارك)" })).toBeVisible();

  // approve the other waiting course
  const other = page.getByRole("button", { name: /^(Approve and publish|وافق وانشر)/ });
  await expect(other).toHaveCount(1);
  await other.click();
  await expect(page.getByText(copy.approvedToast)).toBeVisible();
  await expect(page.getByRole("tab", { name: lang === "en" ? "Courses" : "الدورات", exact: true })).toBeVisible();
});

test("the live tab lists sessions with details links, arrow keys switch tabs", async ({ page, lang }: { page: Page; lang: Language }) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  await page.goto("/admin/content");
  const courses = page.getByRole("tab", { name: copy.tabCourses });
  await courses.focus();
  await page.keyboard.press(lang === "ar" ? "ArrowLeft" : "ArrowRight");
  await expect(page.getByRole("tab", { name: copy.tabLives })).toBeFocused();
  await expect(page).toHaveURL(/tab=lives/);
  await expect(page.getByRole("link", { name: new RegExp(`^${copy.details}`) }).first()).toBeVisible();
  await expect(page.getByText(lang === "en" ? /registered/ : /مسجّل/).first()).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await page.goto("/admin/content");
  await expect(page.getByRole("link", { name: new RegExp(`^${copy.view}`) }).first()).toBeVisible();
});

test.describe("failures", () => {
  test.use({ expectedConsoleErrors: [/status of (409|500)/] });

  test("a refused approval shows the API message", async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    const course = await waitingCourse(page);
    await page.route("**/api/admin/courses/*/approve", (route: Route) =>
      route.fulfill({ status: 409, json: { code: "course_incomplete", message: "That course has no lessons.", fields: {} } }),
    );
    await page.route("**/api/admin/courses/*/request-changes", (route: Route) =>
      route.fulfill({ status: 409, json: { code: "course_not_in_review", message: "Already decided.", fields: {} } }),
    );
    await page.goto("/admin/content");
    await page.getByRole("button", { name: copy.approve(course.title[lang]) }).click();
    await expect(page.getByText("That course has no lessons.")).toBeVisible();
    await page.getByRole("button", { name: copy.changes(course.title[lang]) }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(copy.note).fill("Fix it");
    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(dialog.getByText("Already decided.")).toBeVisible();
  });

  test("empty and error with retry", async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    let failing = true;
    await page.route(COURSES, (route: Route) =>
      failing
        ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } })
        : route.fulfill({
            json: { items: [], total: 0, limit: 20, offset: 0, counts: { in_review: 0, published: 0, draft: 0 } },
          }),
    );
    await page.goto("/admin/content");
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
  test(`${who} gets the panel guard and no request to the courses`, async ({ page, lang }: { page: Page; lang: Language }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route("**/api/admin/courses*", (route: Route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/admin/content");
    await expect(page.getByRole("heading", { name: email ? copy.noAccessTitle : copy.signInTitle })).toBeVisible();
    expect(requested).toBe(false);
  });
}
