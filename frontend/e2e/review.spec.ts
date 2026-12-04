/** Journeys of the review queue (review feature review-queue) in Arabic and English, as the seeded path owner Layla. Read-only: no decision is sent. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    title: "مراجعة المساهمات",
    waiting: "بانتظارك",
    snoozed: "مؤجّلة",
    done: "تمّت",
    empty: "لا شيء هنا.",
    duplicate: "قد يكون مكرّراً.",
    openLink: "افتح الرابط",
    checks: "الفحوصات التلقائية",
    queue: "قائمة المراجعة",
    firstContribution: "مساهمته الأولى",
  },
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    title: "Review contributions",
    waiting: "Waiting",
    snoozed: "Snoozed",
    done: "Done",
    empty: "Nothing here",
    duplicate: "It may be a duplicate.",
    openLink: "Open the link",
    checks: "Automatic checks",
    queue: "Review queue",
    firstContribution: "First contribution",
  },
} as const;

interface QueueRow {
  id: number;
  title: string;
  url: string;
  possible_duplicate: object | null;
}

async function signIn(page: Page, lang: Language, email: string): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page.getByLabel(copy.password).fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page.getByRole("main").getByRole("button", { name: copy.signIn, exact: true }).click();
  await expect(page).not.toHaveURL(/sign-in/);
}

async function queue(page: Page, tab: string): Promise<{ items: QueueRow[]; counts: Record<string, number> }> {
  return (await page.request.get(`/api/owner/paths/web-development/review?tab=${tab}`)).json();
}

test("a visitor and a student see the panel guard, not the queue", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/owner/contributions");
  await expect(page.getByRole("heading", { name: copy.signInTitle })).toBeVisible();
  await signIn(page, lang, "nour@tadrij.example");
  await page.goto("/owner/contributions");
  await expect(page.getByRole("heading", { name: copy.noAccessTitle })).toBeVisible();
  await expect(page.getByRole("tablist")).toHaveCount(0);
});

test("the owner sees the waiting queue, its detail and the duplicate warning", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signIn(page, lang, "layla@tadrij.example");
  const waiting = await queue(page, "waiting");
  const duplicate = waiting.items.find((item) => item.possible_duplicate !== null);
  expect(duplicate).toBeDefined();
  expect(waiting.items.length).toBeGreaterThan(1);

  await page.goto("/owner/contributions");
  await expect(page.getByRole("heading", { level: 1, name: copy.title })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("dir", lang === "ar" ? "rtl" : "ltr");
  const list = page.getByRole("region", { name: copy.queue });
  for (const tab of ["waiting", "snoozed", "done"] as const) {
    await expect(list.getByRole("tab", { name: new RegExp(`${copy[tab]}\\s*\\d+`) })).toBeVisible();
  }
  const rows = list.getByRole("button");
  // Another journey may answer its own rows meanwhile: the rows must match the waiting tab's own count.
  await expect(rows.first()).toBeVisible();
  const waitingTab = list.getByRole("tab", { name: new RegExp(copy.waiting) });
  await expect
    .poll(async () => Number(((await waitingTab.textContent()) ?? "").replace(/\D/g, "")) - (await rows.count()), { timeout: 20_000 })
    .toBe(0);
  await expect(rows.first()).toHaveAttribute("aria-current", "true");

  const detail = page.getByRole("region", {
    name: lang === "ar" ? "الاقتراح" : "Suggestion",
  });
  await expect(detail.getByRole("heading", { level: 2, name: waiting.items[0]?.title })).toBeVisible();
  await expect(detail.getByRole("list", { name: copy.checks }).getByRole("listitem")).toHaveCount(3);
  const link = detail.getByRole("link", { name: new RegExp(copy.openLink) });
  await expect(link).toHaveAttribute("href", waiting.items[0]?.url ?? "");
  await expect(link).toHaveAttribute("rel", /nofollow/);
  await expect(link).toHaveAttribute("target", "_blank");

  // Keyboard: J and K move the selection, which is also kept in the address.
  await page.keyboard.press("j");
  await expect(rows.nth(1)).toHaveAttribute("aria-current", "true");
  await expect(page).toHaveURL(new RegExp(`open=${String(waiting.items[1]?.id)}`));
  await page.keyboard.press("k");
  await expect(rows.first()).toHaveAttribute("aria-current", "true");

  await rows.filter({ hasText: duplicate?.title ?? "" }).click();
  await expect(detail.getByText(copy.duplicate)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("the done tab lists decided rows that cannot be opened", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signIn(page, lang, "layla@tadrij.example");
  await page.goto("/owner/contributions");
  const list = page.getByRole("region", { name: copy.queue });
  // Another journey may decide rows meanwhile, and the page shows the answer it loaded, so compare the
  // list with that answer rather than with a later API read.
  const doneAnswer = page.waitForResponse((response) => {
    const url = new URL(response.url());
    return url.pathname.endsWith("/review") && url.searchParams.get("tab") === "done" && response.ok();
  });
  await list.getByRole("tab", { name: new RegExp(copy.done) }).click();
  await expect(page).toHaveURL(/tab=done/);
  const loaded = ((await (await doneAnswer).json()) as { items: QueueRow[] }).items.length;
  expect(loaded).toBeGreaterThan(0);
  await expect(list.getByRole("listitem")).toHaveCount(loaded, { timeout: 15_000 });
  await expect(list.getByRole("button")).toHaveCount(0);
  await expect(list.getByRole("tab", { name: new RegExp(copy.snoozed) })).toBeVisible();
  // Another journey may snooze rows meanwhile: the API's current snoozed tab says which one shows.
  await list.getByRole("tab", { name: new RegExp(copy.snoozed) }).click();
  await expect
    .poll(
      async () => {
        const rowsShown = await list.getByRole("listitem").count();
        const emptyShown = await list.getByText(copy.empty).count();
        const expected = (await queue(page, "snoozed")).items.length;
        return expected > 0 ? rowsShown === expected && emptyShown === 0 : rowsShown === 0 && emptyShown === 1;
      },
      { timeout: 20_000 },
    )
    .toBe(true);
});

test("the queue fits a phone without sideways page scroll", async ({ page, lang }) => {
  await signIn(page, lang, "layla@tadrij.example");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/owner/contributions");
  await expect(page.getByRole("heading", { level: 1, name: COPY[lang].title })).toBeVisible();
  await expect(
    page.getByRole("region", {
      name: lang === "ar" ? "الاقتراح" : "Suggestion",
    }),
  ).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
