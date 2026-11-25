/** Journeys of "From the community" in the topic panel (contributions feature community) in Arabic and English. */
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    block: "من المجتمع",
    empty: "لا مساهمات في هذا المستوى بعد. كن أول من يقترح مصدراً مفيداً.",
    signUp: "سجّل لتساهم في هذا الموضوع",
    all: "كل مساهمات المسار",
    article: "شرح مبسّط لـ async/await بالعربية",
    ownGit: "قائمة أوامر Git التي أستخدمها يومياً",
    useful: "مفيد",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    submit: "ادخل",
    levelPractitioner: /التمك/,
    levelEssentials: /الأساسيات/,
  },
  en: {
    block: "From the community",
    empty:
      "No contributions at this level yet. Be the first to suggest a helpful resource.",
    signUp: "Sign up to contribute to this topic",
    all: "All path contributions",
    article: "شرح مبسّط لـ async/await بالعربية",
    ownGit: "قائمة أوامر Git التي أستخدمها يومياً",
    useful: "Useful",
    email: "Email",
    password: "Password",
    submit: "Sign in",
    levelPractitioner: /Practitioner/,
    levelEssentials: /Essentials/,
  },
} as const;

const TOPIC = "/roadmaps/web-development?topic=javascript";

function block(page: Page, lang: Language) {
  return page.getByRole("region", { name: COPY[lang].block });
}

test("a visitor sees accepted contributions, switches level and is sent to sign up", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto(`${TOPIC}&level=practitioner`);
  const community = block(page, lang);
  const link = community.getByRole("link", { name: copy.article });
  await expect(link).toBeVisible();
  await expect(link).toHaveAttribute("target", "_blank");
  await expect(link).toHaveAttribute("rel", "noopener noreferrer nofollow ugc");
  await expect(
    community.getByRole("link", { name: new RegExp(copy.useful) }).first(),
  ).toHaveAttribute("href", /\/sign-in\?next=/);
  await expect(community.getByRole("link", { name: copy.all })).toHaveAttribute(
    "href",
    "/roadmaps/web-development/contributions",
  );
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("tab", { name: copy.levelEssentials }).click();
  await expect(community.getByRole("link", { name: copy.article })).toHaveCount(
    0,
  );

  await page.getByRole("tab", { name: copy.levelPractitioner }).click();
  await expect(
    community.getByRole("link", { name: copy.article }),
  ).toBeVisible();
  await expect(
    community.getByRole("link", { name: copy.signUp }),
  ).toHaveAttribute("href", /\/sign-up\?next=/);
});

test("a student marks a contribution useful and undoes it; their own is disabled", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill("nour@masar.example");
  await page
    .getByLabel(copy.password)
    .fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "masar-demo-password");
  await page
    .getByRole("main")
    .getByRole("button", { name: copy.submit, exact: true })
    .click();
  await expect(page).toHaveURL("/dashboard");

  await page.goto(`${TOPIC}&level=practitioner`);
  const community = block(page, lang);
  const vote = community
    .getByRole("button", { name: new RegExp(copy.useful) })
    .first();
  await expect(vote).toHaveAttribute("aria-pressed", "false");
  const before = (await vote.textContent()) ?? "";
  await vote.click();
  await expect(vote).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  const again = block(page, lang)
    .getByRole("button", { name: new RegExp(copy.useful) })
    .first();
  await expect(again).toHaveAttribute("aria-pressed", "true");
  await again.click();
  await expect(again).toHaveAttribute("aria-pressed", "false");
  await expect(again).toHaveText(before);

  await page.goto("/roadmaps/web-development?topic=git&level=essentials");
  const own = block(page, lang)
    .getByRole("listitem")
    .filter({ hasText: copy.ownGit });
  await expect(
    own.getByRole("button", { name: new RegExp(copy.useful) }),
  ).toBeDisabled();
});

test("an empty level invites the first suggestion", async ({ page, lang }) => {
  await page.goto("/roadmaps/web-development?topic=git&level=mastery");
  await expect(block(page, lang).getByText(COPY[lang].empty)).toBeVisible();
});

test.describe("a failed vote", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("a failed vote rolls back and says so", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/sign-in");
    await page.getByLabel(copy.email).fill("nour@masar.example");
    await page
      .getByLabel(copy.password)
      .fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "masar-demo-password");
    await page
      .getByRole("main")
      .getByRole("button", { name: copy.submit, exact: true })
      .click();
    await expect(page).toHaveURL("/dashboard");

    await page.route("**/api/contributions/*/useful", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "server_error", message: "Failed", fields: {} },
      }),
    );
    await page.goto(`${TOPIC}&level=practitioner`);
    const vote = block(page, lang)
      .getByRole("button", { name: new RegExp(copy.useful) })
      .first();
    const before = (await vote.textContent()) ?? "";
    await vote.click();
    await expect(block(page, lang).getByRole("alert")).toBeVisible();
    await expect(vote).toHaveAttribute("aria-pressed", "false");
    await expect(vote).toHaveText(before);
  });
});
