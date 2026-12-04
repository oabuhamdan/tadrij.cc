/** Journeys of the Path editor level tabs (path-editor feature level-editor): Sara writes levels on a topic of her own, Layla reads her seeded ones in Arabic and on a phone. */
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
    tabs: "المستوى",
    essentials: /الأساسيات/,
    switchLabel: "أتح هذا المستوى",
    chips: /غير متاح|مكتمل|يحتاج تفاصيل/,
  },
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    tabs: "Level",
    essentials: /Essentials/,
    chips: /Not available|Complete|Needs details/,
    practitioner: /Practitioner/,
    mastery: /Mastery/,
    switchLabel: "Offer this level",
    summaryAr: "One-line summary (Arabic)",
    summaryEn: "One-line summary (English)",
    hours: "Estimated hours",
    hoursError: "Enter a whole number from 1 to 500.",
    addCondition: "+ Condition",
    conditionAr: "Condition (Arabic)",
    conditionEn: "Condition (English)",
    removeSecond: "Remove condition 2",
    saved: "Saved",
    order: "Offer the level before this one first, and turn off a deeper level before this one.",
    confirm: "Turn off",
    keep: "Keep it",
  },
} as const;

const PATH = "data-analysis";
const MARK = "E2E level topic";

// The journey turns off a level that a deeper one needs on purpose: the server answers 409.
test.use({ expectedConsoleErrors: [/status of 409/] });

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

interface Node {
  slug: string;
  title: { en: string };
}

async function overviewNodes(page: Page): Promise<Node[]> {
  const overview = await (await page.request.get(`/api/owner/paths/${PATH}/editor`)).json();
  return overview.topics as Node[];
}

async function csrf(page: Page): Promise<Record<string, string>> {
  const { token } = await (await page.request.get("/api/csrf")).json();
  return { "X-CSRF-Token": token };
}

/** Removes the topics this journey made (their levels go with them), whatever state it stopped in. */
async function removeMine(page: Page): Promise<void> {
  const headers = await csrf(page);
  for (const node of await overviewNodes(page)) {
    if (!node.title.en.startsWith(MARK)) continue;
    await page.request.delete(`/api/owner/paths/${PATH}/topics/${node.slug}`, { headers });
  }
}

let wrote = false;

test.afterEach(async ({ page }) => {
  if (!wrote) return;
  wrote = false;
  await removeMine(page);
});

async function levelsOf(page: Page, topic: string) {
  const editor = await (
    await page.request.get(`/api/owner/paths/${PATH}/topics/${topic}/editor`)
  ).json();
  return editor.levels as { offered: boolean; hours: number | null; checklist: unknown[] }[];
}

test("the owner switches levels on and off on a topic of her own and sees why a level cannot go", async ({
  page,
  lang,
}) => {
  test.skip(lang !== "en", "one run writes; Arabic is covered read-only");
  const copy = COPY.en;
  await signIn(page, lang, "sara@tadrij.example");
  const first = (await overviewNodes(page))[0] as Node;
  wrote = true;
  const created = await page.request.post(`/api/owner/paths/${PATH}/topics`, {
    headers: await csrf(page),
    data: { kind: "topic", title: { ar: "موضوع المستويات", en: MARK }, comes_after: first.slug },
  });
  expect(created.ok()).toBe(true);
  const { slug } = (await created.json()) as { slug: string };

  await page.goto(`/owner/editor?topic=${slug}`);
  const tabs = page.getByRole("tablist", { name: copy.tabs });
  await expect(tabs.getByRole("tab")).toHaveCount(3);
  await expect(tabs.getByRole("tab", { name: copy.essentials })).toContainText("Not available");

  // Level 3 cannot come before level 2.
  await tabs.getByRole("tab", { name: copy.mastery }).click();
  await page.getByRole("switch", { name: copy.switchLabel }).click();
  await expect(page.getByRole("alert")).toHaveText(copy.order);
  await expect(page.getByRole("switch", { name: copy.switchLabel })).toHaveAttribute("aria-checked", "false");

  // Level 1: nothing is created until the summary and hours are valid.
  await tabs.getByRole("tab", { name: copy.essentials }).click();
  await page.getByRole("switch", { name: copy.switchLabel }).click();
  await page.getByRole("textbox", { name: copy.summaryAr }).fill("ملخص المستوى الأول");
  await page.getByRole("textbox", { name: copy.summaryEn }).fill("First level summary");
  await page.getByRole("textbox", { name: copy.hours }).fill("0");
  await page.getByRole("textbox", { name: copy.hours }).blur();
  await expect(page.getByRole("textbox", { name: copy.hours })).toHaveAttribute("aria-invalid", "true");
  await expect(page.getByText(copy.hoursError)).toBeVisible();
  expect((await levelsOf(page, slug))[0]?.offered).toBe(false);
  await page.getByRole("textbox", { name: copy.hours }).fill("12");
  await expect(page.getByRole("status").filter({ hasText: copy.saved })).toBeVisible();
  expect((await levelsOf(page, slug))[0]).toMatchObject({ offered: true, hours: 12 });
  await expect(tabs.getByRole("tab", { name: copy.essentials })).toContainText("Needs details");

  // Checklist: two lines, remove one, keep the first across a reload.
  await page.getByRole("button", { name: copy.addCondition }).click();
  await page.getByRole("textbox", { name: copy.conditionAr }).fill("شرط أول");
  await page.getByRole("textbox", { name: copy.conditionEn }).fill("First condition");
  await page.getByRole("button", { name: copy.addCondition }).click();
  await page.getByRole("textbox", { name: copy.conditionAr }).nth(1).fill("شرط ثان");
  await page.getByRole("textbox", { name: copy.conditionEn }).nth(1).fill("Second condition");
  await page.getByRole("button", { name: copy.removeSecond }).click();
  await expect.poll(async () => (await levelsOf(page, slug))[0]?.checklist.length).toBe(1);
  await page.reload();
  await expect(page.getByRole("textbox", { name: copy.conditionEn })).toHaveValue("First condition");
  await expect(page.getByRole("textbox", { name: copy.summaryEn })).toHaveValue("First level summary");
  await expectNoSeriousA11yViolations(page);

  // Level 2 on, then level 1 cannot go while level 2 is on.
  await tabs.getByRole("tab", { name: copy.practitioner }).click();
  await page.getByRole("switch", { name: copy.switchLabel }).click();
  await page.getByRole("textbox", { name: copy.summaryAr }).fill("ملخص ثان");
  await page.getByRole("textbox", { name: copy.summaryEn }).fill("Second level summary");
  await page.getByRole("textbox", { name: copy.hours }).fill("5");
  await expect(page.getByRole("status").filter({ hasText: copy.saved })).toBeVisible();
  await tabs.getByRole("tab", { name: copy.essentials }).click();
  await page.getByRole("switch", { name: copy.switchLabel }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: copy.confirm }).click();
  await expect(dialog.getByRole("alert")).toContainText("Offer the level before this one first");
  await dialog.getByRole("button", { name: copy.keep }).click();
  await expect(dialog).toBeHidden();

  // Level 2 off: the confirm names what is lost; the chip goes back.
  await tabs.getByRole("tab", { name: copy.practitioner }).click();
  await page.getByRole("switch", { name: copy.switchLabel }).click();
  await expect(dialog).toContainText("Its summary and conditions are deleted");
  await dialog.getByRole("button", { name: copy.confirm }).click();
  await expect(dialog).toBeHidden();
  await expect(tabs.getByRole("tab", { name: copy.practitioner })).toContainText("Not available");
  expect((await levelsOf(page, slug)).map((level) => level.offered)).toEqual([true, false, false]);
});

test("the owner reads the levels of a seeded topic on a phone, right to left in Arabic", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signIn(page, lang, "layla@tadrij.example");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/owner/editor");
  const tabs = page.getByRole("tablist", { name: copy.tabs });
  await expect(tabs.getByRole("tab")).toHaveCount(3);
  await expect(tabs.getByRole("tab", { name: copy.essentials })).toContainText(copy.chips);
  await expect(page.getByRole("switch", { name: copy.switchLabel })).toBeVisible();
  if (lang === "ar") await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  await expectNoSeriousA11yViolations(page);
});
