/** Journeys of the Path editor resource cards (path-editor feature resource-editor): Sara writes resources on a topic of her own, Layla reads her seeded ones on a phone, in both languages. */
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    add: "+ Add resource",
    save: "Save resource",
    titleAr: "Title (Arabic)",
    titleEn: "Title (English)",
    url: "Main link",
    stepsAr: "Steps (Arabic)",
    stepsEn: "Steps (English)",
    aboutAr: "Description: what is it and why is it here? (Arabic)",
    aboutEn: "Description: what is it and why is it here? (English)",
    kind: "Type",
    project: "Project",
    saved: "Saved",
    invalidUrl: "Enter a full https link, for example https://example.com.",
    both: "Fill both languages or leave both empty.",
    ring: "Details filled: 3 of 5",
    remove: "Delete resource",
    confirm: "Delete",
    unsaved: "Not saved",
    preview: "How a student sees it",
  },
  ar: {
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
    add: "+ أضف مصدراً",
    save: "احفظ المصدر",
    titleAr: "العنوان (بالعربية)",
    titleEn: "العنوان (بالإنجليزية)",
    url: "الرابط الرئيسي",
    stepsAr: "الخطوات (بالعربية)",
    stepsEn: "الخطوات (بالإنجليزية)",
    aboutAr: "الوصف: ما هذا المصدر ولماذا هو هنا؟ (بالعربية)",
    aboutEn: "الوصف: ما هذا المصدر ولماذا هو هنا؟ (بالإنجليزية)",
    kind: "النوع",
    project: "مشروع",
    saved: "تم الحفظ",
    invalidUrl: "أدخل رابط https كاملاً، مثل https://example.com.",
    both: "املأ اللغتين أو اترك كلتيهما فارغة.",
    ring: "التفاصيل المكتملة: 3 من 5",
    remove: "احذف المصدر",
    confirm: "احذف",
    unsaved: "غير محفوظ",
    preview: "معاينة: هكذا يراه الطالب",
  },
} as const;

const PATH = "data-analysis";
/** Each language run names its topic differently: both run at once on the same path. */
const mark = (lang: Language): string => `E2E resource topic ${lang}`;

// The journey sends one address the server refuses (422) on purpose.
test.use({ expectedConsoleErrors: [/status of 422/] });

async function signIn(page: Page, lang: Language, email: string): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page
    .getByLabel(copy.password)
    .fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page.getByRole("main").getByRole("button", { name: copy.signIn, exact: true }).click();
  await expect(page).not.toHaveURL(/sign-in/);
}

async function csrf(page: Page): Promise<Record<string, string>> {
  const { token } = await (await page.request.get("/api/csrf")).json();
  return { "X-CSRF-Token": token };
}

/** Removes the topics this journey made (their levels and resources go with them). */
async function removeMine(page: Page, lang: Language): Promise<void> {
  const headers = await csrf(page);
  const overview = await (await page.request.get(`/api/owner/paths/${PATH}/editor`)).json();
  for (const node of overview.topics as { slug: string; title: { en: string } }[]) {
    if (!node.title.en.startsWith(mark(lang))) continue;
    await page.request.delete(`/api/owner/paths/${PATH}/topics/${node.slug}`, { headers });
  }
}

let wrote = false;

test.afterEach(async ({ page, lang }) => {
  if (!wrote) return;
  wrote = false;
  await removeMine(page, lang);
});

/** A topic of Sara's with level 1 offered, made through the API. */
async function makeTopic(page: Page, lang: Language): Promise<string> {
  const headers = await csrf(page);
  const overview = await (await page.request.get(`/api/owner/paths/${PATH}/editor`)).json();
  wrote = true;
  const created = await page.request.post(`/api/owner/paths/${PATH}/topics`, {
    headers,
    data: {
      kind: "topic",
      title: { ar: "موضوع المصادر", en: mark(lang) },
      comes_after: overview.topics[0].slug,
    },
  });
  expect(created.ok()).toBe(true);
  const { slug } = (await created.json()) as { slug: string };
  const level = await page.request.put(`/api/owner/paths/${PATH}/topics/${slug}/levels/1`, {
    headers,
    data: { summary: { ar: "ملخص", en: "Summary" }, hours: 3, checklist: [] },
  });
  expect(level.ok()).toBe(true);
  return slug;
}

async function resourcesOf(page: Page, topic: string) {
  const editor = await (
    await page.request.get(`/api/owner/paths/${PATH}/topics/${topic}/editor`)
  ).json();
  return editor.levels[0].resources as {
    kind: string;
    url: string | null;
    steps: { en: string }[];
    detail_count: number;
  }[];
}

test("the owner adds, saves, edits and deletes a resource and sees what a student sees", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signIn(page, lang, "sara@tadrij.example");
  const topic = await makeTopic(page, lang);
  await page.goto(`/owner/editor?topic=${topic}`);

  await page.getByRole("button", { name: copy.add }).click();
  const titleAr = page.getByLabel(copy.titleAr, { exact: true });
  await expect(titleAr).toBeFocused();
  await expect(page.getByText(copy.unsaved, { exact: true })).toBeVisible();

  // A half-valid resource is not sent: the fields say why.
  await page.getByRole("button", { name: copy.save }).click();
  await expect(titleAr).toHaveAttribute("aria-invalid", "true");
  expect(await resourcesOf(page, topic)).toHaveLength(0);

  await titleAr.fill("دورة تجريبية");
  await page.getByLabel(copy.titleEn, { exact: true }).fill("Sample course");
  await page.getByLabel(copy.url, { exact: true }).fill("http://example.com/a");
  await page.getByLabel(copy.aboutAr, { exact: true }).fill("وصف");
  await page.getByRole("button", { name: copy.save }).click();
  await expect(page.getByText(copy.invalidUrl)).toBeVisible();
  await expect(page.getByText(copy.both)).toBeVisible();
  expect(await resourcesOf(page, topic)).toHaveLength(0);

  // The server's own refusal of an address the browser accepts shows on the field.
  await page.getByLabel(copy.url, { exact: true }).fill("https://localhost/a");
  await page.getByLabel(copy.aboutEn, { exact: true }).fill("About it");
  await page.getByLabel(copy.stepsAr, { exact: true }).fill("1. شاهد\n2) ابنِ");
  await page.getByLabel(copy.stepsEn, { exact: true }).fill("1. Watch\n2) Build");
  await page.getByRole("button", { name: copy.save }).click();
  await expect(page.getByText(copy.invalidUrl)).toBeVisible();
  await expect(page.getByLabel(copy.url, { exact: true })).toHaveAttribute("aria-invalid", "true");
  expect(await resourcesOf(page, topic)).toHaveLength(0);

  // Editing the field clears the server's message; the valid resource saves.
  await page.getByLabel(copy.url, { exact: true }).fill("https://example.com/course");
  await expect(page.getByText(copy.invalidUrl)).toBeHidden();
  await page.getByRole("button", { name: copy.save }).click();
  await expect(page.getByRole("status").filter({ hasText: copy.saved })).toBeVisible();
  const saved = await resourcesOf(page, topic);
  expect(saved).toHaveLength(1);
  expect(saved[0]).toMatchObject({ kind: "video", url: "https://example.com/course" });
  expect(saved[0]?.steps.map((step) => step.en)).toEqual(["Watch", "Build"]);
  await expect(page.getByRole("img", { name: copy.ring })).toBeVisible();

  // The preview is the visitor's card; its link opens safely.
  const preview = page.getByRole("complementary", { name: copy.preview });
  await expect(preview).toContainText(lang === "en" ? "Sample course" : "دورة تجريبية");
  const link = preview.getByRole("link").first();
  await expect(link).toHaveAttribute("href", "https://example.com/course");
  await expect(link).toHaveAttribute("rel", "noopener noreferrer");
  await expectNoSeriousA11yViolations(page);

  // A project has no main link; steps round-trip one per line after a reload.
  await page.getByLabel(copy.kind, { exact: true }).selectOption({ label: copy.project });
  await expect(page.getByLabel(copy.url, { exact: true })).toHaveCount(0);
  await page.getByLabel(copy.kind, { exact: true }).selectOption({ index: 0 });
  await page.reload();
  await page.getByRole("button", { expanded: false }).filter({ hasText: /Sample course|دورة تجريبية/ }).click();
  await expect(page.getByLabel(copy.stepsEn, { exact: true })).toHaveValue("Watch\nBuild");

  // Delete asks first, then the resource is gone for the visitor too.
  await page.getByRole("button", { name: copy.remove }).click();
  await page.getByRole("dialog").getByRole("button", { name: copy.confirm, exact: true }).click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect.poll(async () => (await resourcesOf(page, topic)).length).toBe(0);
});

test("the owner reads the resource cards of a seeded level on a phone", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signIn(page, lang, "layla@tadrij.example");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/owner/editor");
  const cards = page.locator("ul[aria-label] > li").filter({ has: page.getByRole("img") });
  const first = cards.first().getByRole("button", { expanded: false }).first();
  await expect(first).toBeVisible();
  await first.click();
  await expect(page.getByRole("complementary", { name: copy.preview })).toBeVisible();
  if (lang === "ar") await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  await expectNoSeriousA11yViolations(page);
});
