/** Journeys of "My contributions" (contributions feature my-contributions) in Arabic and English, signed in as the seeded student. */
import type { Page, Route } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    title: "مساهماتي",
    tabs: { all: "الكل", review: "قيد المراجعة", accepted: "مقبولة", changes: "تحتاج تعديلاً" },
    chips: { review: "قيد المراجعة", accepted: "مقبولة ومنشورة", changes: "مطلوب تعديل", declined: "لم تُقبل" },
    closures: "شرح الـ Closures بالأمثلة",
    git: "قائمة أوامر Git التي أستخدمها يومياً",
    hooks: "فيديو: React Hooks في 15 دقيقة",
    paid: "دورة CSS مدفوعة",
    owner: "ليلى",
    resend: "عدّلت، أعد الإرسال",
    send: "أعد الإرسال للمراجعة",
    seeTopic: "شاهدها في الموضوع",
    sentToast: "أُعيد الإرسال للمراجعة",
    titleLabel: "العنوان",
    titleMissing: "اكتب عنواناً.",
    notEditable: "لم يعد تعديل هذا الاقتراح ممكناً",
    newButton: "+ اقترح مصدراً جديداً",
    dialog: "اقترح مصدراً",
    kind: "النوع",
    url: "الرابط",
    reason: "لماذا يفيد المتعلّمين؟",
    sendNew: "أرسل للمراجعة",
    sentMessage: "أُرسل اقتراحك للمراجعة",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
  },
  en: {
    title: "My contributions",
    tabs: { all: "All", review: "In review", accepted: "Accepted", changes: "Needs changes" },
    chips: { review: "In review", accepted: "Accepted and published", changes: "Changes requested", declined: "Not accepted" },
    closures: "شرح الـ Closures بالأمثلة",
    git: "قائمة أوامر Git التي أستخدمها يومياً",
    hooks: "فيديو: React Hooks في 15 دقيقة",
    paid: "دورة CSS مدفوعة",
    owner: "Layla",
    resend: "I edited it, resend",
    send: "Resend for review",
    seeTopic: "See it in the topic",
    sentToast: "Sent again for review",
    titleLabel: "Title",
    titleMissing: "Enter a title.",
    notEditable: "This suggestion can no longer be edited",
    newButton: "+ Suggest a new resource",
    dialog: "Suggest a resource",
    kind: "Type",
    url: "Link",
    reason: "Why does it help learners?",
    sendNew: "Send for review",
    sentMessage: "Your suggestion was sent for review",
    signInTitle: "Sign in to open your panel",
    email: "Email",
    password: "Password",
    signIn: "Sign in",
  },
} as const;

async function signInAsNour(page: Page, lang: Language, email = "nour@masar.example"): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page.getByLabel(copy.password).fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "masar-demo-password");
  await page.getByRole("main").getByRole("button", { name: copy.signIn, exact: true }).click();
  await expect(page).toHaveURL(inLanguage("/dashboard"));
}

function row(page: Page, title: string) {
  return page.getByRole("listitem").filter({ hasText: title });
}

/** Answers the list with the real data, but with the changes-requested row already resent once `state.resent` is set (the shared database keeps its seeded statuses). */
async function fakeResend(page: Page, state: { resent: boolean; fail: boolean; bodies: unknown[] }): Promise<void> {
  await page.route("**/api/me/contributions?*", async (route: Route) => {
    const response = await route.fetch();
    const data = (await response.json()) as {
      items: { title: string; status: string; can_resend: boolean; note: string | null; resubmitted_at: string | null }[];
      counts: { in_review: number; changes_requested: number };
    };
    if (state.resent) {
      for (const item of data.items) {
        if (item.status !== "changes_requested") continue;
        Object.assign(item, { status: "in_review", can_resend: false, note: null, resubmitted_at: "2026-01-01T00:00:00Z" });
      }
      data.counts.in_review += 1;
      data.counts.changes_requested = 0;
    }
    await route.fulfill({ response, json: data });
  });
  await page.route("**/api/me/contributions/*/resend", async (route: Route) => {
    if (state.fail) {
      await route.fulfill({ status: 409, json: { code: "not_editable", message: "Not editable", fields: {} } });
      return;
    }
    state.bodies.push(route.request().postDataJSON());
    state.resent = true;
    await route.fulfill({ status: 200, json: {} });
  });
}

test("a student sees every status with its note and filters by tab", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAsNour(page, lang);
  await page.goto("/my/contributions");
  await expect(page.getByRole("heading", { level: 1, name: copy.title })).toBeVisible();
  await expect(page.getByRole("link", { name: copy.title })).toHaveAttribute("aria-current", "page");

  await expect(row(page, copy.closures).getByText(copy.chips.review)).toBeVisible();
  const git = row(page, copy.git);
  await expect(git.getByText(copy.chips.accepted)).toBeVisible();
  await expect(git.getByText(copy.owner)).toBeVisible();
  await expect(git.getByRole("link", { name: copy.seeTopic })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps/web-development?topic=git&level=essentials"),
  );
  await expect(git.getByText(/18/)).toBeVisible();
  await expect(row(page, copy.hooks).getByRole("button", { name: copy.resend })).toBeVisible();
  await expect(row(page, copy.paid).getByText(copy.chips.declined)).toBeVisible();
  await expect(row(page, copy.closures).getByRole("link", { name: copy.closures })).toHaveAttribute("target", "_blank");
  await expectNoSeriousA11yViolations(page);

  const accepted = page.getByRole("button", { name: new RegExp(copy.tabs.accepted) });
  await accepted.click();
  await expect(page).toHaveURL(/status=accepted/);
  await expect(accepted).toHaveAttribute("aria-pressed", "true");
  await expect(row(page, copy.git)).toBeVisible();
  await expect(row(page, copy.paid)).toHaveCount(0);

  await page.goto("/my/contributions?status=changes_requested");
  await expect(page.getByRole("button", { name: new RegExp(copy.tabs.changes) })).toHaveAttribute("aria-pressed", "true");
  await expect(row(page, copy.hooks)).toBeVisible();
  await expect(row(page, copy.git)).toHaveCount(0);
});

test("a student edits and resends a suggestion that needed changes", async ({ page, lang }) => {
  const copy = COPY[lang];
  const state = { resent: false, fail: false, bodies: [] as unknown[] };
  await signInAsNour(page, lang);
  await fakeResend(page, state);
  await page.goto("/my/contributions");
  const hooks = row(page, copy.hooks);
  await hooks.getByRole("button", { name: copy.resend }).click();
  const title = hooks.getByLabel(copy.titleLabel);
  await expect(title).toHaveValue(copy.hooks);
  await title.fill("");
  await hooks.getByRole("button", { name: copy.send }).click();
  await expect(hooks.getByText(copy.titleMissing)).toBeVisible();
  await expect(title).toBeFocused();
  await expectNoSeriousA11yViolations(page);

  await title.fill("React Hooks, updated");
  await hooks.getByRole("button", { name: copy.send }).click();
  await expect(page.getByText(copy.sentToast)).toBeVisible();
  const updated = row(page, "React Hooks, updated");
  await expect.poll(() => state.bodies.length).toBe(1);
  await expect(page.getByRole("listitem").filter({ hasText: copy.chips.changes })).toHaveCount(0);
  await expect(page.getByRole("listitem").filter({ hasText: copy.hooks }).getByText(copy.chips.review)).toBeVisible();
  await expect(updated).toHaveCount(0);
});

test("a student resends an edited suggestion for real and sees it in review", async ({ page, lang }) => {
  test.skip(lang !== "en", "one real resend per run: the seeded row for this account moves to review for good");
  const copy = COPY[lang];
  await signInAsNour(page, lang, "ahmad@masar.example");
  await page.goto("/my/contributions");
  const changes = page.getByRole("button", { name: new RegExp(copy.tabs.changes) });
  await expect(changes.locator("strong")).toHaveText("1");
  const branching = row(page, "شرح الفروع في Git بالرسوم");
  await branching.getByRole("button", { name: copy.resend }).click();
  await branching.getByLabel(copy.titleLabel).fill("Git branching, illustrated");
  await branching.getByRole("button", { name: copy.send }).click();
  await expect(page.getByText(copy.sentToast)).toBeVisible();
  const resent = row(page, "Git branching, illustrated");
  await expect(resent.getByText(copy.chips.review)).toBeVisible();
  await expect(resent.getByRole("button", { name: copy.resend })).toHaveCount(0);
  await expect(changes.locator("strong")).toHaveText("0");
  await expect(page.getByRole("button", { name: new RegExp(copy.tabs.review) }).locator("strong")).toHaveText("1");
});

test.describe("a resend that is refused", () => {
  test.use({ expectedConsoleErrors: [/status of 409/] });

  test("a 409 shows an alert and keeps the form", async ({ page, lang }) => {
    const copy = COPY[lang];
    const state = { resent: false, fail: true, bodies: [] as unknown[] };
    await signInAsNour(page, lang);
    await fakeResend(page, state);
    await page.goto("/my/contributions");
    const hooks = row(page, copy.hooks);
    await hooks.getByRole("button", { name: copy.resend }).click();
    await hooks.getByRole("button", { name: copy.send }).click();
    await expect(hooks.getByRole("status").filter({ hasText: copy.notEditable })).toBeVisible();
    await expect(hooks.getByLabel(copy.titleLabel)).toHaveValue(copy.hooks);
  });
});

test("a student opens the new-suggestion dialog from the page", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAsNour(page, lang);
  await page.goto("/my/contributions");
  await page.getByRole("button", { name: copy.newButton }).first().click();
  const dialog = page.getByRole("dialog", { name: copy.dialog });
  await expect(dialog.getByLabel(copy.kind)).toBeVisible();
  await dialog.getByRole("button", { name: copy.sendNew }).click();
  await expect(dialog.getByText(copy.titleMissing)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
});

test("a new suggestion appears in review at the top of All", async ({ page, lang }) => {
  test.skip(lang !== "en", "one real send per run: the account may send five suggestions a minute and the clock is frozen");
  const copy = COPY[lang];
  await signInAsNour(page, lang);
  await page.goto("/my/contributions");
  await page.getByRole("button", { name: copy.newButton }).first().click();
  const dialog = page.getByRole("dialog", { name: copy.dialog });
  await dialog.getByLabel(copy.titleLabel).fill("A fresh guide to Git branching");
  await dialog.getByLabel(copy.url).fill("https://example.org/e2e-my-contributions-new");
  await dialog.getByLabel(copy.reason).fill("Clear pictures of branches");
  await dialog.getByRole("button", { name: copy.sendNew }).click();
  await expect(dialog.getByRole("status").filter({ hasText: copy.sentMessage })).toBeVisible();
  await page.keyboard.press("Escape");
  const fresh = row(page, "A fresh guide to Git branching");
  await expect(fresh.getByText(copy.chips.review)).toBeVisible();
});

test.describe("a visitor", () => {
  test.use({ expectedConsoleErrors: [/status of 401/] });

  test("sees the panel sign-in prompt", async ({ page, lang }) => {
    await page.goto("/my/contributions");
    await expect(page.getByRole("heading", { name: COPY[lang].signInTitle })).toBeVisible();
  });
});
