/**
 * Journeys of the admin Contributions and reports screen (admin-content feature reports, A05)
 * and of the "Report" link on community cards, in Arabic and English.
 * The seeded reports are shared with other specs that read the public community list, so the
 * Arabic run answers the report endpoints from an in-test copy; the English run uses the real API
 * on the one seeded contribution no other spec asserts, and restores it in `finally`.
 */
import type { Page, Route } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    title: "المساهمات والبلاغات · تدريج",
    heading: "المساهمات والبلاغات",
    reports: "بلاغات عن مساهمات منشورة",
    open: (n: number) => `${n} مفتوحة`,
    hide: (title: string) => `أخفِها: ${title}`,
    keep: (title: string) => `أبقِها: ${title}`,
    undo: (title: string) => `تراجع: ${title}`,
    hiddenToast: "أُخفيت: لم تعد تظهر في المسار",
    keptToast: "أُبقيت: تبقى في المسار",
    hiddenChip: "مخفية",
    keptChip: "أُبقيت",
    openChip: "مفتوح",
    errorTitle: "تعذّر تحميل البلاغات",
    retry: "أعد المحاولة",
    emptyTitle: "لا بلاغات",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    report: (title: string) => `أبلِغ عن ${title}`,
    dialog: "الإبلاغ عن هذه المساهمة",
    reason: "ما المشكلة فيها؟",
    tooShort: "اكتب 5 أحرف على الأقل.",
    send: "أرسل البلاغ",
    sent: "شكراً. سينظر المشرفون في الأمر.",
    already: "سبق أن أبلغت عن هذه المساهمة.",
    limited: "بلاغات كثيرة. انتظر دقيقة ثم حاول مجدداً.",
    email: "البريد الإلكتروني",
  },
  en: {
    title: "Contributions and reports · Tadrij",
    heading: "Contributions and reports",
    reports: "Reports on published contributions",
    open: (n: number) => `${n} open`,
    hide: (title: string) => `Hide it: ${title}`,
    keep: (title: string) => `Keep it: ${title}`,
    undo: (title: string) => `Undo: ${title}`,
    hiddenToast: "Hidden: it no longer shows on the path",
    keptToast: "Kept: it stays on the path",
    hiddenChip: "Hidden",
    keptChip: "Kept",
    openChip: "Open",
    errorTitle: "Reports could not load",
    retry: "Try again",
    emptyTitle: "No reports",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    report: (title: string) => `Report ${title}`,
    dialog: "Report this contribution",
    reason: "What is wrong with it?",
    tooShort: "Write at least 5 characters.",
    send: "Send report",
    sent: "Thank you. The admins will look at it.",
    already: "You already reported this contribution.",
    limited: "Too many reports. Wait a minute and try again.",
    email: "Email",
  },
} as const;

/** Seeded sample contributions: the first row's report is on the one other specs read, the second is free to hide. */
const KEPT_TITLE = "شرح مبسّط لـ async/await بالعربية";
const HIDDEN_TITLE = "بناء قائمة مهام بـ React في 20 دقيقة";
const OWN_TITLE = "قائمة أوامر Git التي أستخدمها يومياً";
const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const REPORTS = "**/api/admin/reports*";
const PUBLIC_LIST = "/api/paths/web-development/contributions?limit=50";

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

interface Report {
  id: number;
  state: "open" | "hidden" | "kept";
  contribution: { title: string; hidden: boolean };
}
interface ReportPage {
  items: Report[];
  open: number;
}

async function publicTitles(page: Page): Promise<string[]> {
  const body = (await (await page.request.get(PUBLIC_LIST)).json()) as {
    items: { title: string }[];
  };
  return body.items.map((item) => item.title);
}

/** Answers the report endpoints from a copy of the real list, so the shared seed never changes. */
async function interceptReports(page: Page): Promise<void> {
  let copy: ReportPage | null = null;
  await page.route(REPORTS, async (route: Route) => {
    if (route.request().method() !== "GET") return route.fallback();
    copy ??= (await (await route.fetch()).json()) as ReportPage;
    return route.fulfill({
      json: {
        ...copy,
        open: copy.items.filter((item) => item.state === "open").length,
      },
    });
  });
  await page.route("**/api/admin/reports/*/*", async (route: Route) => {
    const [id, action] = new URL(route.request().url()).pathname
      .split("/")
      .slice(-2);
    const report = copy?.items.find((item) => String(item.id) === id);
    if (!report) return route.fallback();
    report.state =
      action === "hide" ? "hidden" : action === "keep" ? "kept" : "open";
    return route.fulfill({ json: report });
  });
}

function row(page: Page, title: string) {
  return page.getByRole("listitem").filter({ hasText: title });
}

test("an admin hides a report, undoes it, keeps another and undoes that", async ({
  page,
  lang,
}: {
  page: Page;
  lang: Language;
}) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  if (lang === "ar") await interceptReports(page);
  await page.goto("/admin/contributions");
  await expect(page).toHaveTitle(copy.title);
  await expect(
    page.getByRole("heading", { level: 1, name: copy.heading }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: copy.reports })).toBeVisible();
  await expect(page.getByText(copy.open(2), { exact: true })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  try {
    await page.getByRole("button", { name: copy.hide(HIDDEN_TITLE) }).click();
    await expect(page.getByText(copy.hiddenToast)).toBeVisible();
    await expect(
      row(page, HIDDEN_TITLE).getByText(copy.hiddenChip, { exact: true }),
    ).toBeVisible();
    await expect(page.getByText(copy.open(1), { exact: true })).toBeVisible();
    if (lang === "en")
      expect(await publicTitles(page)).not.toContain(HIDDEN_TITLE);

    await page.getByRole("button", { name: copy.undo(HIDDEN_TITLE) }).click();
    await expect(
      row(page, HIDDEN_TITLE).getByText(copy.openChip, { exact: true }),
    ).toBeVisible();
    await expect(page.getByText(copy.open(2), { exact: true })).toBeVisible();
    if (lang === "en") expect(await publicTitles(page)).toContain(HIDDEN_TITLE);

    await page.getByRole("button", { name: copy.keep(KEPT_TITLE) }).click();
    await expect(page.getByText(copy.keptToast)).toBeVisible();
    await expect(
      row(page, KEPT_TITLE).getByText(copy.keptChip, { exact: true }),
    ).toBeVisible();
    await page.getByRole("button", { name: copy.undo(KEPT_TITLE) }).click();
    await expect(
      row(page, KEPT_TITLE).getByText(copy.openChip, { exact: true }),
    ).toBeVisible();
  } finally {
    if (lang === "en") await restoreSeed(page);
  }
});

/** Puts every report back to open through the API, so a failed run leaves the seed as found. */
async function restoreSeed(page: Page): Promise<void> {
  const list = (await (
    await page.request.get("/api/admin/reports?state=all&limit=50")
  ).json()) as ReportPage;
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  for (const report of list.items.filter((item) => item.state !== "open")) {
    await page.request.post(`/api/admin/reports/${report.id}/reopen`, {
      headers: { "X-CSRF-Token": csrf.token },
    });
  }
}

test.describe("failures", () => {
  test.use({ expectedConsoleErrors: [/status of (404|409|429|500)/] });

  test("a failing action shows the API message and the buttons come back", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    await page.route("**/api/admin/reports/*/keep", (route: Route) =>
      route.fulfill({
        status: 404,
        json: {
          code: "report_not_found",
          message: "That report is gone.",
          fields: {},
        },
      }),
    );
    await page.goto("/admin/contributions");
    await page.getByRole("button", { name: copy.keep(KEPT_TITLE) }).click();
    await expect(page.getByText("That report is gone.")).toBeVisible();
    await expect(
      page.getByRole("button", { name: copy.keep(KEPT_TITLE) }),
    ).toBeEnabled();
  });

  test("empty and error with retry", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    let failing = true;
    await page.route(REPORTS, (route: Route) => {
      if (failing)
        return route.fulfill({
          status: 500,
          json: { code: "internal_error", message: "x", fields: {} },
        });
      return route.fulfill({
        json: { items: [], total: 0, limit: 50, offset: 0, open: 0 },
      });
    });
    await page.goto("/admin/contributions");
    await expect(
      page.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    failing = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(
      page.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
    await expect(page.getByText(copy.open(0), { exact: true })).toBeVisible();
  });
});

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard and no request to the reports`, async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route(REPORTS, (route: Route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/admin/contributions");
    await expect(
      page.getByRole("heading", {
        name: email ? copy.noAccessTitle : copy.signInTitle,
      }),
    ).toBeVisible();
    expect(requested).toBe(false);
  });
}

test.describe("report link failures", () => {
  test.use({ expectedConsoleErrors: [/status of (409|429)/] });

  test("a student reports a contribution from the topic page; own and visitor have no link", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    const topic =
      "/roadmaps/web-development/javascript?level=practitioner";
    await page.goto(topic);
    await expect(
      page.getByRole("link", { name: copy.report(KEPT_TITLE) }),
    ).toHaveCount(0);
    await expect(
      page.getByRole("button", { name: copy.report(KEPT_TITLE) }),
    ).toHaveCount(0);

    await signInAs(page, "nour@tadrij.example");
    let status = 201;
    const bodies: unknown[] = [];
    await page.route(
      "**/api/community/contributions/*/report",
      (route: Route) => {
        bodies.push(route.request().postDataJSON());
        if (status === 409)
          return route.fulfill({
            status,
            json: { code: "already_reported", message: "x", fields: {} },
          });
        return route.fulfill({ status: 201, json: { status: "reported" } });
      },
    );
    await page.goto(topic);
    await expect(
      page.getByRole("button", { name: copy.report(OWN_TITLE) }),
    ).toHaveCount(0);

    const opener = page.getByRole("button", { name: copy.report(KEPT_TITLE) });
    await opener.click();
    const dialog = page.getByRole("dialog", { name: copy.dialog });
    await expect(dialog).toBeVisible();
    await dialog.getByLabel(copy.reason).fill("bad");
    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(dialog.getByText(copy.tooShort)).toBeVisible();
    expect(bodies).toHaveLength(0);
    await expectNoSeriousA11yViolations(page);

    status = 409;
    await dialog.getByLabel(copy.reason).fill("The link needs a payment now.");
    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(dialog.getByText(copy.already)).toBeVisible();

    status = 201;
    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(dialog).toBeHidden();
    await expect(page.getByText(copy.sent)).toBeVisible();
    await expect(opener).toBeFocused();
    expect(bodies.at(-1)).toEqual({ reason: "The link needs a payment now." });
  });

  test("the path contributions page offers the report link and shows the rate limit", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    await signInAs(page, "nour@tadrij.example");
    await page.route(
      "**/api/community/contributions/*/report",
      (route: Route) =>
        route.fulfill({
          status: 429,
          json: { code: "rate_limited", message: "x", fields: {} },
        }),
    );
    await page.goto("/roadmaps/web-development/contributions");
    await page.getByRole("button", { name: copy.report(KEPT_TITLE) }).click();
    const dialog = page.getByRole("dialog", { name: copy.dialog });
    await dialog.getByLabel(copy.reason).fill("Shows an annoying ad.");
    await dialog.getByRole("button", { name: copy.send }).click();
    await expect(dialog.getByText(copy.limited)).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
  });
});
