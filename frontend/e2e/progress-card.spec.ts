/** Journeys of the progress card (feature progress-card): the learner's switch on My roadmap and the public card, in Arabic and English. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    name: "سارة الطالبة",
    first: "سارة",
    panel: "شارك تقدّمي",
    switch: "شارك تقدّمي كبطاقة عامة",
    publicNote: /اسمك الأول وهذا المسار والمستوى/,
    stopped: /الرابط القديم يتوقف عن العمل فوراً/,
    needsLevel: "أكمل مستوى أولاً",
    headline: /سارة · مستوى الأساسيات في/,
    start: /ابدأ هذا المسار/,
    note: /يظهر هنا الاسم الأول فقط/,
    unavailable: "بطاقة التقدّم هذه غير متاحة",
    share: "مشاركة",
    retry: "أعد المحاولة",
    loadFailed: "تعذّر تحميل إعداد المشاركة.",
    errorTitle: "تعذّر تحميل البطاقة",
  },
  en: {
    name: "Sara Student",
    first: "Sara",
    panel: "Share my progress",
    switch: "Share my progress as a public card",
    publicNote: /your first name, this path and the level you reached/,
    stopped: /The old link stops working at once/,
    needsLevel: "Finish a level first",
    headline: /Sara reached Essentials in/,
    start: /Start this path/,
    note: /Only a first name is shown here/,
    unavailable: "This progress card is not available",
    share: "Share",
    retry: "Try again",
    loadFailed: "We could not load your sharing setting.",
    errorTitle: "The card could not load",
  },
} as const;

const SLUG = "web-development";

async function csrf(page: Page): Promise<string> {
  return ((await (await page.request.get("/api/csrf")).json()) as { token: string }).token;
}

/** A fresh learner who has optionally finished Essentials of the whole path, so no seeded account is touched. */
async function signUp(page: Page, lang: Language, completeEssentials: boolean): Promise<void> {
  const created = await page.request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await csrf(page) },
    data: { display_name: COPY[lang].name, email: `learner-${randomUUID()}@mail.example`, password: `pw-${randomUUID()}` },
  });
  expect(created.status()).toBe(201);
  if (!completeEssentials) return;
  const headers = { "X-CSRF-Token": await csrf(page) };
  const complete = async (topic: string): Promise<void> => {
    const done = await page.request.put(`/api/me/paths/${SLUG}/topics/${topic}/levels/essentials`, { headers });
    expect(done.status()).toBe(200);
  };
  for (const topic of ["html", "javascript", "git"]) await complete(topic);
  const fork = await page.request.put(`/api/me/paths/${SLUG}/forks/fork/choice`, { headers, data: { topic: "react" } });
  expect(fork.status()).toBe(200);
  for (const topic of ["react", "projects", "deployment"]) await complete(topic);
}

/** Turns the card off through the API (used in `finally` so a failed journey leaves no card behind). */
async function switchOffByApi(page: Page): Promise<void> {
  await page.request.delete(`/api/me/paths/${SLUG}/share`, { headers: { "X-CSRF-Token": await csrf(page) } });
}

test("a learner turns the card on, a visitor sees only the first name, path and level, and turning it off closes the link", async ({
  page,
  browser,
  baseURL,
  lang,
}) => {
  const copy = COPY[lang];
  await signUp(page, lang, true);
  try {
    await page.goto(inLanguage(`/my/roadmap?path=${SLUG}`));
    const panel = page.getByRole("region", { name: copy.panel });
    const toggle = panel.getByRole("switch", { name: copy.switch });
    await expect(toggle).toHaveAttribute("aria-checked", "false");
    await expect(panel).toContainText(copy.publicNote);
    await expectNoSeriousA11yViolations(page);

    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-checked", "true");
    const link = panel.locator("code");
    await expect(link).toContainText("/p/");
    await expect(panel.getByRole("button", { name: copy.share })).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    const address = new URL((await link.textContent()) ?? "");

    const visitor = await browser.newContext({ baseURL });
    try {
      const card = await visitor.newPage();
      await card.goto(address.pathname);
      await expect(card.getByRole("heading", { level: 1 })).toHaveText(copy.headline);
      await expect(card.getByRole("link", { name: copy.start })).toHaveAttribute("href", new RegExp(`/roadmaps/${SLUG}$`));
      await expect(card.getByText(copy.note)).toBeVisible();
      await expect(card.locator("main")).not.toContainText("@");
      await expect(card.locator("html")).toHaveAttribute("dir", lang === "ar" ? "rtl" : "ltr");
      await expect(card.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
      await expectNoSeriousA11yViolations(card);

      await toggle.click();
      await expect(toggle).toHaveAttribute("aria-checked", "false");
      await expect(panel.getByRole("status").filter({ hasText: copy.stopped })).toBeVisible();

      await card.reload();
      await expect(card.getByRole("heading", { level: 1 })).toHaveText(copy.unavailable);
      await expectNoSeriousA11yViolations(card);
    } finally {
      await visitor.close();
    }
  } finally {
    await switchOffByApi(page);
  }
});

test.describe("before a completed level", () => {
  test.use({ expectedConsoleErrors: [/status of 409/] });

  test("the server refuses and the switch is disabled with the hint", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signUp(page, lang, false);
    await page.goto(inLanguage(`/my/roadmap?path=${SLUG}`));
    const panel = page.getByRole("region", { name: copy.panel });
    const toggle = panel.getByRole("switch", { name: copy.switch });
    await expect(toggle).toBeEnabled();
    await toggle.click();
    await expect(toggle).toBeDisabled();
    await expect(toggle).toHaveAttribute("aria-checked", "false");
    await expect(panel).toContainText(copy.needsLevel);
    await expectNoSeriousA11yViolations(page);
  });
});

test.describe("load errors", () => {
  test.use({ expectedConsoleErrors: [/status of (500|404)/] });

  test("the panel says it could not load and recovers on retry", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signUp(page, lang, false);
    let failing = true;
    await page.route(`**/api/me/paths/${SLUG}/share`, (route) =>
      failing
        ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } })
        : route.continue(),
    );
    await page.goto(inLanguage(`/my/roadmap?path=${SLUG}`));
    const panel = page.getByRole("region", { name: copy.panel });
    await expect(panel.getByRole("alert")).toHaveText(copy.loadFailed);
    failing = false;
    await panel.getByRole("button", { name: copy.retry }).click();
    await expect(panel.getByRole("switch", { name: copy.switch })).toBeVisible();
  });

  test("the public card shows an error with retry and recovers", async ({ page, lang }) => {
    const copy = COPY[lang];
    let failing = true;
    await page.route("**/api/progress-cards/*", (route) =>
      failing
        ? route.fulfill({ status: 500, json: { code: "internal_error", message: "x", fields: {} } })
        : route.fulfill({ status: 404, json: { code: "card_not_found", message: "x", fields: {} } }),
    );
    await page.goto(inLanguage("/p/some-token"));
    await expect(page.getByRole("heading", { name: copy.errorTitle })).toBeVisible();
    await expectNoSeriousA11yViolations(page);
    failing = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.unavailable);
  });
});
