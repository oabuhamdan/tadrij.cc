/** Journeys of the Path editor "Topic map" tab (path-editor feature topic-map) in English and Arabic, as the seeded path owners. */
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
    addTopic: "+ موضوع",
    titleAr: "العنوان بالعربية",
    titleEn: "العنوان بالإنجليزية",
    comesAfter: "يأتي بعد",
    add: "أضف",
    saved: "تم الحفظ",
    remove: "احذف هذا الموضوع",
    confirm: "احذف",
    followers: "أزل المواضيع التي تأتي بعده أولاً.",
    levels: /من 3 مستويات/,
    list: "المواضيع بترتيب المسار",
    selected: "الموضوع المحدّد",
  },
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    addTopic: "+ Topic",
    titleAr: "Title in Arabic",
    titleEn: "Title in English",
    comesAfter: "Comes after",
    add: "Add",
    saved: "Saved",
    remove: "Delete this topic",
    confirm: "Delete",
    followers: "Remove the topics that come after it first.",
    levels: /of 3 levels/,
    list: "Topics in route order",
    selected: "Selected topic",
  },
} as const;

const PATH = "data-analysis";

// The journeys delete a topic that others come after on purpose: the server answers 409.
test.use({ expectedConsoleErrors: [/status of 409/] });

async function signIn(page: Page, lang: Language, email: string): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page
    .getByLabel(copy.password)
    .fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page
    .getByRole("main")
    .getByRole("button", { name: copy.signIn, exact: true })
    .click();
  await expect(page).not.toHaveURL(/sign-in/);
}

interface Node {
  slug: string;
  kind: string;
  title: { ar: string; en: string };
  comes_after: { slug: string }[];
}

async function topicCount(page: Page): Promise<number> {
  const overview = await (
    await page.request.get(`/api/owner/paths/${PATH}/editor`)
  ).json();
  return overview.stats.topics as number;
}

async function nodes(page: Page): Promise<Node[]> {
  const overview = await (
    await page.request.get(`/api/owner/paths/${PATH}/editor`)
  ).json();
  return overview.topics as Node[];
}

/** Removes the topics this journey made (their English title starts with the marker), whatever state it stopped in. */
async function removeMine(page: Page): Promise<void> {
  const { token } = await (await page.request.get("/api/csrf")).json();
  for (const node of await nodes(page)) {
    if (!node.title.en.startsWith(MARK)) continue;
    await page.request.delete(`/api/owner/paths/${PATH}/topics/${node.slug}`, {
      headers: { "X-CSRF-Token": token },
    });
  }
  expect((await nodes(page)).filter((n) => n.title.en.startsWith(MARK))).toEqual([]);
}

const MARK = "E2E map topic";
let wrote = false;

test.afterEach(async ({ page }) => {
  if (!wrote) return;
  wrote = false;
  await removeMine(page);
});

// Adds a topic of its own to Sara's path (no other journey asserts its topics) and deletes it again;
// afterEach removes it if the journey stopped early. Only the English run writes.
test("the owner adds, renames, moves and deletes a topic, and is told when a topic cannot go", async ({
  page,
  lang,
}) => {
  test.skip(lang !== "en", "one run writes; Arabic is covered read-only");
  const copy = COPY[lang];
  await signIn(page, lang, "sara@tadrij.example");
  const before = await nodes(page);
  const count = await topicCount(page);
  const first = before[0] as Node;
  await page.goto("/owner/editor");
  await expect(page.getByRole("button", { name: copy.levels }).first()).toBeVisible();

  // A topic that others come after cannot be deleted.
  await page.getByRole("button", { name: new RegExp(`^${first.title.en}, `) }).click();
  await expect(page).toHaveURL(new RegExp(`topic=${first.slug}`));
  await page.getByRole("button", { name: copy.remove }).click();
  const confirm = page.getByRole("dialog");
  await confirm.getByRole("button", { name: copy.confirm }).click();
  await expect(confirm.getByRole("alert")).toHaveText(copy.followers);
  await page.keyboard.press("Escape");
  await expect(confirm).toBeHidden();

  // Add a topic after the selected one.
  wrote = true;
  await page.getByRole("button", { name: copy.addTopic }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: copy.add }).click();
  await expect(dialog.getByRole("textbox", { name: copy.titleEn })).toHaveAttribute("aria-invalid", "true");
  await dialog.getByRole("textbox", { name: copy.titleAr }).fill("موضوع تجريبي");
  await dialog.getByRole("textbox", { name: copy.titleEn }).fill(MARK);
  await dialog.getByRole("button", { name: copy.add }).click();
  await expect(dialog).toBeHidden();
  const mine = (await nodes(page)).find((n) => n.title.en === MARK) as Node;
  expect(mine.comes_after[0]?.slug).toBe(first.slug);
  await expect(page).toHaveURL(new RegExp(`topic=${mine.slug}`));
  await expect(
    page.getByRole("tab", { name: new RegExp(`${count + 1}$`) }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { level: 3, name: MARK })).toBeVisible();

  // Rename: autosaved, the node on the map follows.
  const renamed = `${MARK} renamed`;
  await page.getByRole("textbox", { name: copy.titleEn }).fill(renamed);
  await expect(page.getByRole("status").filter({ hasText: copy.saved })).toBeVisible();
  await expect(page.getByRole("button", { name: new RegExp(`^${renamed}, `) })).toBeVisible();
  expect((await nodes(page)).find((n) => n.slug === mine.slug)?.title.en).toBe(renamed);

  // Change what it comes after: itself is not offered.
  const select = page.getByRole("combobox", { name: copy.comesAfter });
  const offered = await select.locator("option").evaluateAll((items) =>
    items.map((item) => (item as HTMLOptionElement).value),
  );
  expect(offered).not.toContain(mine.slug);
  const other = before.find((n) => n.kind === "topic" && n.slug !== first.slug);
  expect(other).toBeDefined();
  await select.selectOption(other?.slug ?? "");
  await expect
    .poll(async () => (await nodes(page)).find((n) => n.slug === mine.slug)?.comes_after[0]?.slug)
    .toBe(other?.slug);
  await expectNoSeriousA11yViolations(page);

  // Delete it: confirm, the header count returns.
  await page.getByRole("button", { name: copy.remove }).click();
  await page.getByRole("dialog").getByRole("button", { name: copy.confirm }).click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(page).not.toHaveURL(/topic=/);
  await expect(
    page.getByRole("tab", { name: new RegExp(`${count}$`) }),
  ).toBeVisible();
  expect((await nodes(page)).map((n) => n.slug)).toEqual(before.map((n) => n.slug));
});

test("the owner reads the topic map in Arabic, right to left", async ({ page, lang }) => {
  test.skip(lang !== "ar", "the English run writes and reads in English");
  const copy = COPY.ar;
  await signIn(page, lang, "sara@tadrij.example");
  const [first, second] = (await nodes(page)) as [Node, Node];
  await page.goto("/owner/editor");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  // The trail starts at the right edge in Arabic: the first topic is drawn right of the second.
  const firstBox = await page.locator(`button[data-node="${first.slug}"]`).boundingBox();
  const secondBox = await page.locator(`button[data-node="${second.slug}"]`).boundingBox();
  expect(firstBox?.x ?? 0).toBeGreaterThan(secondBox?.x ?? 0);
  const node = page.getByRole("button", { name: copy.levels }).first();
  await expect(node).toBeVisible();
  await expect(page.getByText(copy.selected)).toBeVisible();
  await expect(page.getByRole("textbox", { name: copy.titleAr })).toHaveValue(first.title.ar);
  await page.getByRole("button", { name: copy.remove }).click();
  await page.getByRole("dialog").getByRole("button", { name: copy.confirm }).click();
  await expect(page.getByRole("dialog").getByRole("alert")).toHaveText(copy.followers);
  await expectNoSeriousA11yViolations(page);
});

test("the topic map becomes a list on a phone without sideways page scroll", async ({ page, lang }) => {
  await signIn(page, lang, "layla@tadrij.example");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/owner/editor");
  const list = page.getByRole("list", { name: COPY[lang].list });
  await expect(list.getByRole("button", { name: COPY[lang].levels }).first()).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  await expectNoSeriousA11yViolations(page);
});
