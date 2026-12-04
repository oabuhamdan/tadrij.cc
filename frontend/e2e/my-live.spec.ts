/** Journeys of the student's page `/my/live` (my-live feature, screen S05) in Arabic and English; frozen clock Tue 20 Oct 2026 17:00 Amman. */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, addressPrefix, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    registered: "سجّلت فيها",
    recordings: "تسجيلات فاتتك",
    today: "اليوم",
    startsIn: "تبدأ بعد 1 س و 30 د",
    joinOpens: /انضم · يُفتح 6:20/,
    join: /^انضم/,
    add: "أضف إلى التقويم",
    details: "التفاصيل",
    watch: "شاهد التسجيل",
    calendar: "اعرض التقويم",
    partOf: /^.*ضمن /,
    retry: "أعد المحاولة",
    sideLive: /جلساتي المباشرة/,
  },
  en: {
    signInTitle: "Sign in to open your panel",
    registered: "Registered",
    recordings: "Recordings you missed",
    today: "Today",
    startsIn: "starts in 1h 30m",
    joinOpens: /Join · opens 6:20/,
    join: /^Join/,
    add: "Add to calendar",
    details: "Details",
    watch: "Watch recording",
    calendar: "View calendar",
    partOf: /Part of /,
    retry: "Try again",
    sideLive: /My live sessions/,
  },
} as const;

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

async function signInAsDemo(page: Page): Promise<void> {
  const token = (
    (await (await page.request.get("/api/csrf")).json()) as { token: string }
  ).token;
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": token },
    data: { email: "nour@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

test("a visitor at /my/live is asked to sign in", async ({ page, lang }) => {
  await page.goto("/my/live");
  await expect(
    page.getByRole("heading", { name: COPY[lang].signInTitle }),
  ).toBeVisible();
});

test("the seeded student sees today's session, the later one, the recording and the badge", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  await page.goto("/my/live");
  await expect(
    page.getByRole("heading", { name: copy.registered }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: copy.recordings }),
  ).toBeVisible();

  const todayCard = page
    .getByRole("listitem")
    .filter({ hasText: copy.startsIn });
  await expect(todayCard.getByText(copy.today, { exact: true })).toBeVisible();
  const waiting = todayCard.getByRole("button", { name: copy.joinOpens });
  await expect(waiting).toHaveAttribute("aria-disabled", "true");
  await expect(todayCard.getByRole("link", { name: copy.join })).toHaveCount(0);

  const later = page
    .getByRole("listitem")
    .filter({ hasText: "Intro to JavaScript Q&A" });
  await expect(later.getByRole("button", { name: copy.add })).toBeVisible();
  await expect(later.getByRole("link", { name: copy.details })).toHaveAttribute(
    "href",
    new RegExp(`^${addressPrefix()}\\/live\\/[a-z0-9-]+$`),
  );

  const recording = page
    .getByRole("listitem")
    .filter({ has: page.getByRole("link", { name: copy.watch }) });
  await expect(recording).toHaveCount(1);
  await expect(recording.getByText(copy.partOf)).toBeVisible();
  await expect(
    recording.getByRole("link", { name: copy.watch }),
  ).toHaveAttribute("href", new RegExp(`^${addressPrefix()}\\/live\\/[a-z0-9-]+$`));
  await expect(page.getByRole("link", { name: copy.calendar })).toHaveAttribute(
    "href",
    inLanguage("/calendar"),
  );

  const sideLink = page
    .getByRole("link", { name: copy.sideLive })
    .filter({ hasText: "1" });
  await expect(sideLink.first()).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("when the join window opens the page refetches once and shows a safe Join link", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await signInAsDemo(page);
  let calls = 0;
  await page.route("**/api/me/live/registrations**", async (route) => {
    calls += 1;
    const response = await route.fetch();
    const body = (await response.json()) as {
      items: Record<string, unknown>[];
    };
    const [first] = body.items;
    Object.assign(first ?? {}, {
      join_opens_at: "2026-10-20T13:50:00Z",
      starts_at: "2026-10-20T14:00:00Z",
      ends_at: "2026-10-20T15:30:00Z",
      join_url: calls > 1 ? "https://zoom.us/j/sample" : null,
    });
    await route.fulfill({ response, json: body });
  });
  await page.goto("/my/live");
  const join = page.getByRole("link", { name: copy.join });
  await expect(join).toHaveAttribute("href", "https://zoom.us/j/sample");
  await expect(join).toHaveAttribute("target", "_blank");
  await expect(join).toHaveAttribute("rel", "noopener noreferrer");
  expect(calls).toBe(2);
});

test.describe("load failure", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });
  test("a failed registrations load shows the error state and retry recovers", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    await signInAsDemo(page);
    let failing = true;
    await page.route("**/api/me/live/registrations**", (route) =>
      failing
        ? route.fulfill({
            status: 500,
            contentType: "application/json",
            body: JSON.stringify({
              code: "server_error",
              message: "x",
              fields: {},
            }),
          })
        : route.continue(),
    );
    await page.goto("/my/live");
    await expect(page.getByRole("alert")).toBeVisible();
    failing = false;
    await page.getByRole("button", { name: copy.retry }).click();
    await expect(
      page.getByRole("button", { name: copy.joinOpens }),
    ).toBeVisible();
  });
});
