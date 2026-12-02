/** Journeys of "From the community" in the topic panel (contributions feature community) in Arabic and English. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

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
    inLanguage("/roadmaps/web-development/contributions"),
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
  await expect(page).toHaveURL(inLanguage("/dashboard"));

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
    await expect(page).toHaveURL(inLanguage("/dashboard"));

    await page.route("**/api/contributions/*/useful", (route) =>
      route.fulfill({
        status: 500,
        json: { code: "server_error", message: "Failed", fields: {} },
      }),
    );
    await page.goto(`${TOPIC}&level=practitioner`);
    const vote = block(page, lang)
      .getByRole("button", { name: new RegExp(copy.useful) })
      .last();
    // The other vote journey toggles the first contribution on the same seeded database, so this one
    // votes on the last and checks the state is unchanged rather than assuming it starts unpressed.
    const pressed = await vote.getAttribute("aria-pressed");
    const before = (await vote.textContent()) ?? "";
    await vote.click();
    await expect(block(page, lang).getByRole("alert")).toBeVisible();
    await expect(vote).toHaveAttribute("aria-pressed", pressed ?? "false");
    await expect(vote).toHaveText(before);
  });
});

async function signInAsNour(page: Page, lang: Language): Promise<void> {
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
  await expect(page).toHaveURL(inLanguage("/dashboard"));
}

const FORM = {
  ar: {
    open: "+ ساهم في هذا الموضوع",
    kind: "النوع",
    title: "العنوان",
    url: "الرابط",
    reason: "لماذا يفيد المتعلّمين؟",
    send: "أرسل للمراجعة",
    cancel: "إلغاء",
    sent: "أُرسل اقتراحك للمراجعة",
    follow: "تابعه في مساهماتي",
    duplicate: "هذا الرابط اقتُرح من قبل لهذا المستوى.",
    badUrl: "أدخل رابط https صحيحاً، مثل \u2066https://example.org/guide\u2069.",
  },
  en: {
    open: "+ Contribute to this topic",
    kind: "Type",
    title: "Title",
    url: "Link",
    reason: "Why does it help learners?",
    send: "Send for review",
    cancel: "Cancel",
    sent: "Your suggestion was sent for review",
    follow: "Follow it in My contributions",
    duplicate: "This link was already suggested for this topic level.",
    badUrl: "Enter a valid https link, for example https://example.org/guide.",
  },
} as const;

test.describe("sending a suggestion", () => {
  test.use({ expectedConsoleErrors: [/status of 409/] });

  test("a student sends a suggestion, sees it is in review, and a repeated link is refused", async ({
    page,
    lang,
  }) => {
    const form = FORM[lang];
    await signInAsNour(page, lang);
    await page.goto(`${TOPIC}&level=essentials`);
    const community = block(page, lang);

    const open = community.getByRole("button", { name: form.open });
    await open.click();
    await expect(community.getByLabel(form.kind)).toBeFocused();
    await community.getByRole("button", { name: form.cancel }).click();
    await expect(open).toBeFocused();

    await open.click();
    await community.getByRole("button", { name: form.send }).click();
    await expect(community.getByLabel(form.title)).toBeFocused();
    await community.getByLabel(form.url).fill("http://example.org/x");
    await community.getByRole("button", { name: form.send }).click();
    await expect(community.getByLabel(form.url)).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    await expect(community.getByText(form.badUrl)).toBeVisible();

    const link = `https://example.org/e2e-suggestion-${lang}`;
    await community.getByLabel(form.title).fill("Guide to the basics");
    await community.getByLabel(form.url).fill(link);
    await community
      .getByLabel(form.reason)
      .fill("Clear examples for beginners");
    await expectNoSeriousA11yViolations(page);
    await community.getByRole("button", { name: form.send }).click();
    const sent = community.getByRole("status").filter({ hasText: form.sent });
    await expect(sent).toBeVisible();
    await expect(sent.getByRole("link", { name: form.follow })).toHaveAttribute(
      "href",
      inLanguage("/my/contributions"),
    );
    await expect(community.getByText("Guide to the basics")).toHaveCount(0);

    await page.goto(`${TOPIC}&level=essentials`);
    await community.getByRole("button", { name: form.open }).click();
    await community.getByLabel(form.title).fill("Guide to the basics");
    await community.getByLabel(form.url).fill(link);
    await community
      .getByLabel(form.reason)
      .fill("Clear examples for beginners");
    await community.getByRole("button", { name: form.send }).click();
    await expect(community.getByText(form.duplicate)).toBeVisible();
    await expect(community.getByLabel(form.url)).toHaveAttribute(
      "aria-describedby",
      /error/,
    );
  });
});
