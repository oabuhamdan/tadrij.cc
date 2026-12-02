/** Journeys of the Contact Us page (spec feature `contact`): form, errors, confirmation, layout. */
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  inLanguage,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    title: "تواصل معنا",
    name: "الاسم",
    email: "البريد الإلكتروني",
    subject: "الموضوع",
    message: "رسالتك",
    send: "أرسل الرسالة",
    sentTitle: "أُرسلت رسالتك إلى بريد الفريق",
    again: "أرسل رسالة أخرى",
    browse: "تصفّح المسارات",
    nameMissing: "اكتب اسمك.",
    emailMissing: "اكتب بريدك الإلكتروني لنردّ عليك.",
    messageMissing: "اكتب رسالتك.",
    trainer: "أريد أن أصبح مدرّباً",
    notSent: "لم تُرسل رسالتك",
    tooMany: "رسائل كثيرة",
    other: "طرق أخرى",
    faq: "أسئلة شائعة",
    faqQuestion: "هل المحتوى مجاني؟",
    faqAnswer: "نعم، في هذه المرحلة.",
    dir: "rtl",
  },
  en: {
    title: "Contact Us",
    name: "Name",
    email: "Email",
    subject: "Subject",
    message: "Your message",
    send: "Send message",
    sentTitle: "Your message was sent to the team's email",
    again: "Send another message",
    browse: "Browse roadmaps",
    nameMissing: "Enter your name.",
    emailMissing: "Enter your email so we can reply.",
    messageMissing: "Write your message.",
    trainer: "I want to become a trainer",
    notSent: "Your message was not sent",
    tooMany: "Too many messages",
    other: "Other ways",
    faq: "Frequently asked questions",
    faqQuestion: "Is the content free?",
    faqAnswer: "Yes, at this stage.",
    dir: "ltr",
  },
} as const;

const PHONE = { width: 390, height: 844 };

async function fill(page: Page, lang: Language): Promise<void> {
  const copy = COPY[lang];
  await page.getByLabel(copy.name).fill("Lina Haddad");
  await page.getByLabel(copy.email).fill("lina@example.com");
  await page
    .getByLabel(copy.message)
    .fill("Hello team, I have a question about a path.");
}

test("the page opens from the navbar with the intro, the address and the FAQ", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/");
  await page
    .getByRole("banner")
    .getByRole("link", { name: copy.title, exact: true })
    .click();
  await expect(page).toHaveURL(/\/contact$/);
  await expect(
    page.getByRole("heading", { level: 1, name: copy.title }),
  ).toBeVisible();
  await expect(
    page
      .getByRole("banner")
      .getByRole("link", { name: copy.title, exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(page.locator("html")).toHaveAttribute("dir", copy.dir);
  await expect(page.getByLabel(copy.email)).toHaveAttribute("dir", "ltr");

  await expect(
    page.getByRole("heading", { level: 2, name: copy.other }),
  ).toBeVisible();
  const address = page.getByRole("main").locator('a[href^="mailto:"]');
  await expect(address).toHaveAttribute("dir", "ltr");

  await expect(
    page.getByRole("heading", { level: 2, name: copy.faq }),
  ).toBeVisible();
  await page.getByText(copy.faqQuestion).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText(copy.faqAnswer)).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("an empty send names each wrong field and sends nothing; a valid one shows the confirmation", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  let posts = 0;
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().endsWith("/api/contact"))
      posts += 1;
  });
  await page.goto("/contact");
  await page.getByRole("button", { name: copy.send }).click();
  await expect(page.getByText(copy.nameMissing)).toBeVisible();
  await expect(page.getByText(copy.emailMissing)).toBeVisible();
  await expect(page.getByText(copy.messageMissing)).toBeVisible();
  await expect(page.getByLabel(copy.name)).toBeFocused();
  await expect(page.getByLabel(copy.name)).toHaveAttribute(
    "aria-invalid",
    "true",
  );
  expect(posts).toBe(0);
  await expectNoSeriousA11yViolations(page);

  await fill(page, lang);
  await page.getByRole("button", { name: copy.send }).click();
  const heading = page.getByRole("heading", { level: 2, name: copy.sentTitle });
  await expect(heading).toBeFocused();
  await expect(page.getByRole("link", { name: copy.browse })).toHaveAttribute(
    "href",
    inLanguage("/roadmaps"),
  );
  expect(posts).toBe(1);
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("button", { name: copy.again }).click();
  await expect(page.getByLabel(copy.name)).toBeFocused();
  await expect(page.getByLabel(copy.name)).toHaveValue("");
  await expect(page.getByLabel(copy.message)).toHaveValue("");
});

test("?subject= preselects a valid subject and ignores others", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/contact?subject=become_trainer");
  await expect(page.getByLabel(copy.subject)).toHaveValue("become_trainer");
  await page.goto("/contact?subject=nonsense");
  await expect(page.getByLabel(copy.subject)).toHaveValue("course_question");
  await expect(page.getByRole("option", { name: copy.trainer })).toHaveCount(1);
});

test.describe("forced failures", () => {
  // The browser logs each forced failed request itself.
  test.use({
    expectedConsoleErrors: [
      /^Failed to load resource: the server responded with a status of (429|503)/,
    ],
  });

  for (const [status, code, alertTitle] of [
    [503, "mail_unavailable", "notSent"],
    [429, "rate_limited", "tooMany"],
  ] as const) {
    test(`a ${status} answer shows its alert and keeps the typed text`, async ({
      page,
      lang,
    }) => {
      const copy = COPY[lang];
      await page.route("**/api/contact", (route) =>
        route.fulfill({ status, json: { code, message: "x", fields: {} } }),
      );
      await page.goto("/contact");
      await fill(page, lang);
      await page.getByRole("button", { name: copy.send }).click();
      await expect(page.getByRole("alert")).toContainText(copy[alertTitle]);
      await expect(page.getByLabel(copy.message)).toHaveValue(
        "Hello team, I have a question about a path.",
      );
      await expect(page.getByLabel(copy.email)).toHaveValue("lina@example.com");
    });
  }
});

test("at phone width the columns stack with no horizontal scroll", async ({
  page,
}) => {
  await page.setViewportSize(PHONE);
  await page.goto("/contact");
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  const form = await page.locator("form").boundingBox();
  const aside = await page.locator("aside").boundingBox();
  if (!form || !aside) throw new Error("form and aside should be on the page");
  expect(aside.y).toBeGreaterThan(form.y + form.height - 1);
});
