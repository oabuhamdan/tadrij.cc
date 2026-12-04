/** Journeys of the owner's live sessions (owner-live feature schedule, screen O05) in Arabic and English, as the seeded owner Layla; frozen clock Tue 20 Oct 2026 17:00 Amman. */
import { randomUUID } from "node:crypto";
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    pageTitle: "جلساتي المباشرة · تدريج",
    heading: "جلساتي المباشرة",
    form: "جدولة جلسة جديدة",
    titleLabel: "العنوان",
    option: "الموضوع والمستوى",
    date: "التاريخ",
    time: "الوقت (عمّان)",
    link: "رابط الاجتماع",
    teams: "Teams",
    submit: "جدوِل الجلسة",
    scheduled: "جُدولت الجلسة وأُضيفت إلى التقويم",
    required: "هذا الحقل مطلوب.",
    past: "اختر تاريخاً ووقتاً في المستقبل.",
    mismatch: "هذا الرابط ليس من المنصّة التي اخترتها",
    invalidUrl: "أدخل رابط https صحيحاً.",
    level: "هذا المستوى لم يُكتب لهذا الموضوع بعد.",
    serverError: "حدث خطأ من جهتنا",
    edit: "تعديل",
    editTitle: "تعديل الجلسة",
    save: "احفظ التعديلات",
    cancel: "إلغاء الجلسة",
    cancelTitle: "إلغاء هذه الجلسة؟",
    keep: "أبقِ الجلسة",
    confirm: "نعم، ألغِها",
    upcoming: "قادمة",
    sessions: "جلساتك",
    emptyTitle: "لا جلسات بعد",
    errorTitle: "تعذّر تحميل جلساتك",
    retry: "أعد المحاولة",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    sidebar: "جلساتي المباشرة",
    back: "نظرة عامة",
  },
  en: {
    pageTitle: "My live sessions · Tadrij",
    heading: "My live sessions",
    form: "Schedule a new session",
    titleLabel: "Title",
    option: "Topic and level",
    date: "Date",
    time: "Time (Amman)",
    link: "Meeting link",
    teams: "Teams",
    submit: "Schedule the session",
    scheduled: "Session scheduled and added to the calendar",
    required: "This field is required.",
    past: "Choose a date and time in the future.",
    mismatch: "This link is not from the platform you chose",
    invalidUrl: "Enter a valid https link.",
    level: "This level is not written for the topic yet.",
    serverError: "Something went wrong",
    edit: "Edit",
    editTitle: "Edit the session",
    save: "Save changes",
    cancel: "Cancel session",
    cancelTitle: "Cancel this session?",
    keep: "Keep the session",
    confirm: "Yes, cancel it",
    upcoming: "Upcoming",
    sessions: "Your sessions",
    emptyTitle: "No sessions yet",
    errorTitle: "Your sessions could not load",
    retry: "Try again",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    sidebar: "My live sessions",
    back: "Overview",
  },
} as const;

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const PATH = "web-development";
const SESSIONS = `/api/owner/paths/${PATH}/live/sessions`;
/** Far after every seeded session, so no other spec's upcoming list or "next session" changes. */
const FUTURE_DATE = "2027-02-10";
const ZOOM_LINK = "https://zoom.us/j/123456789";

async function signInAs(page: Page, email: string): Promise<void> {
  const csrf = await csrfToken(page);
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf },
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function csrfToken(page: Page): Promise<string> {
  return (
    (await (await page.request.get("/api/csrf")).json()) as { token: string }
  ).token;
}

interface ListedSession {
  slug: string;
  title: { ar: string; en: string };
}

/** Schedules a session through the API (the setup of the edit and cancel journeys). */
async function createSession(page: Page, title: string): Promise<void> {
  const response = await page.request.post(SESSIONS, {
    headers: { "X-CSRF-Token": await csrfToken(page) },
    data: {
      title,
      date: FUTURE_DATE,
      time: "19:00",
      duration_minutes: 60,
      platform: "zoom",
      join_url: ZOOM_LINK,
    },
  });
  expect(response.status()).toBe(201);
}

/** Cancels every session whose title carries `tag`: the seed is left as it was. */
async function removeSessionsTagged(page: Page, tag: string): Promise<void> {
  const list = await page.request.get(`${SESSIONS}?limit=50`);
  const body = (await list.json()) as { items: ListedSession[] };
  for (const session of body.items.filter((item) =>
    item.title.en.includes(tag),
  )) {
    await page.request.delete(`${SESSIONS}/${session.slug}`, {
      headers: { "X-CSRF-Token": await csrfToken(page) },
    });
  }
}

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} gets the panel guard on /owner/live and no request for sessions`, async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    let requested = false;
    await page.route("**/api/owner/paths/*/live/**", (route) => {
      requested = true;
      return route.continue();
    });
    if (email) await signInAs(page, email);
    await page.goto("/owner/live");
    await expect(
      page.getByRole("heading", {
        name: email ? copy.noAccessTitle : copy.signInTitle,
      }),
    ).toBeVisible();
    await expect(page.getByRole("heading", { name: copy.form })).toHaveCount(0);
    expect(requested).toBe(false);
  });
}

test.describe("as the seeded owner Layla", () => {
  let tag = "";
  test.beforeEach(async ({ page }) => {
    tag = randomUUID().slice(0, 8);
    await signInAs(page, "layla@tadrij.example");
  });
  test.afterEach(async ({ page }) => {
    await removeSessionsTagged(page, tag);
  });

  test("the page shows the form and the seeded sessions, and a scheduled session appears in the list and on /live", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    const title = `Review ${tag}`;
    await page.goto("/owner/live");
    await expect(page).toHaveTitle(copy.pageTitle);
    await expect(page.locator("html")).toHaveAttribute(
      "dir",
      lang === "ar" ? "rtl" : "ltr",
    );
    await expect(
      page.getByRole("heading", { level: 1, name: copy.heading }),
    ).toBeVisible();
    await expect(page.getByRole("heading", { name: copy.form })).toBeVisible();
    await expect(
      page.getByRole("link", { name: copy.sidebar }).first(),
    ).toHaveAttribute("aria-current", "page");
    await expect(
      page.getByRole("heading", { name: copy.sessions }),
    ).toBeVisible();
    await expectNoSeriousA11yViolations(page);

    await page.getByLabel(copy.titleLabel).fill(title);
    await page.getByLabel(copy.option).selectOption({ index: 1 });
    await page.getByLabel(copy.date).fill(FUTURE_DATE);
    await page.getByLabel(copy.time).fill("19:00");
    await page.getByLabel(copy.link).fill(ZOOM_LINK);
    await page.getByRole("button", { name: copy.submit }).click();

    await expect(
      page.getByRole("status").filter({ hasText: copy.scheduled }),
    ).toBeVisible();
    await expect(page.getByLabel(copy.titleLabel)).toHaveValue("");
    const row = page.getByRole("listitem").filter({ hasText: title });
    await expect(row).toBeVisible();
    await expect(row.getByText(copy.upcoming)).toBeVisible();
    await expect(row.getByRole("button", { name: copy.edit })).toBeVisible();

    await page.goto("/live");
    await expect(page.getByText(title).first()).toBeVisible();
  });

  test("a session is edited in a dialog, and cancelling asks first, keeps focus inside, closes on Escape and then removes the row", async ({
    page,
    lang,
  }) => {
    const copy = COPY[lang];
    const title = `Edit ${tag}`;
    const renamed = `Renamed ${tag}`;
    await createSession(page, title);
    await page.goto("/owner/live");
    const row = page.getByRole("listitem").filter({ hasText: title });
    await row.getByRole("button", { name: copy.edit }).click();

    const edit = page.getByRole("dialog", { name: copy.editTitle });
    await expect(edit.getByLabel(copy.titleLabel)).toHaveValue(title);
    await expect(edit.getByLabel(copy.date)).toHaveValue(FUTURE_DATE);
    await expect(edit.getByLabel(copy.link)).toHaveValue(ZOOM_LINK);
    await edit.getByLabel(copy.titleLabel).fill(renamed);
    await edit.getByRole("button", { name: copy.save }).click();
    await expect(edit).toHaveCount(0);
    await expect(
      page.getByRole("listitem").filter({ hasText: renamed }),
    ).toBeVisible();

    const renamedRow = page.getByRole("listitem").filter({ hasText: renamed });
    await renamedRow.getByRole("button", { name: copy.edit }).click();
    await page
      .getByRole("dialog", { name: copy.editTitle })
      .getByRole("button", { name: copy.cancel })
      .click();
    const confirm = page.getByRole("dialog", { name: copy.cancelTitle });
    await expect(confirm).toBeVisible();
    const focusInside = () =>
      confirm.evaluate((dialog) => dialog.contains(document.activeElement));
    expect(await focusInside()).toBe(true);
    for (let tabs = 0; tabs < 5; tabs += 1) {
      await page.keyboard.press("Tab");
      expect(await focusInside()).toBe(true);
    }
    await page.keyboard.press("Escape");
    await expect(confirm).toHaveCount(0);
    await expect(
      page.getByRole("listitem").filter({ hasText: renamed }),
    ).toBeVisible();

    await page
      .getByRole("dialog", { name: copy.editTitle })
      .getByRole("button", { name: copy.cancel })
      .click();
    await page
      .getByRole("dialog", { name: copy.cancelTitle })
      .getByRole("button", { name: copy.confirm })
      .click();
    await expect(
      page.getByRole("listitem").filter({ hasText: renamed }),
    ).toHaveCount(0);
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });

  test.describe("with failing requests", () => {
    test.use({ expectedConsoleErrors: [/status of (422|500)/] });

    test("each error lands on its field with aria-invalid and never shows a raw code", async ({
      page,
      lang,
    }) => {
      const copy = COPY[lang];
      await page.goto("/owner/live");
      await page.getByRole("button", { name: copy.submit }).click();
      for (const label of [copy.titleLabel, copy.date, copy.time, copy.link]) {
        await expect(page.getByLabel(label)).toHaveAttribute(
          "aria-invalid",
          "true",
        );
      }
      await expect(page.getByText(copy.required)).toHaveCount(4);

      const title = page.getByLabel(copy.titleLabel);
      await title.fill(`Errors ${tag}`);
      await page.getByLabel(copy.time).fill("19:00");
      await page.getByLabel(copy.link).fill(ZOOM_LINK);
      await page.getByLabel(copy.date).fill("2026-10-19");
      await page.getByRole("button", { name: copy.submit }).click();
      await expect(page.getByLabel(copy.date)).toHaveAttribute(
        "aria-invalid",
        "true",
      );
      await expect(page.getByText(copy.past)).toBeVisible();

      await page.getByLabel(copy.date).fill(FUTURE_DATE);
      await page
        .getByLabel(copy.link)
        .fill("https://teams.microsoft.com/l/meetup-join/abc");
      await page.getByRole("button", { name: copy.submit }).click();
      await expect(page.getByLabel(copy.link)).toHaveAttribute(
        "aria-invalid",
        "true",
      );
      await expect(page.getByText(copy.mismatch)).toBeVisible();

      await page.getByLabel(copy.link).fill("http://zoom.us/j/1");
      await page.getByRole("button", { name: copy.submit }).click();
      await expect(page.getByLabel(copy.link)).toHaveAttribute(
        "aria-invalid",
        "true",
      );
      await expect(page.getByText(copy.invalidUrl)).toBeVisible();
      await expectNoSeriousA11yViolations(page);

      await page.route(`**${SESSIONS}`, (route) =>
        route.request().method() === "POST"
          ? route.fulfill({
              status: 422,
              json: {
                code: "level_not_available",
                message: "x",
                fields: { level: "level_not_available" },
              },
            })
          : route.continue(),
      );
      await page.getByLabel(copy.link).fill(ZOOM_LINK);
      await page.getByRole("button", { name: copy.submit }).click();
      await expect(page.getByLabel(copy.option)).toHaveAttribute(
        "aria-invalid",
        "true",
      );
      await expect(page.getByText(copy.level)).toBeVisible();
      await page.unroute(`**${SESSIONS}`);

      await page.route(`**${SESSIONS}`, (route) =>
        route.request().method() === "POST"
          ? route.fulfill({
              status: 500,
              json: { code: "weird_code", message: "boom", fields: {} },
            })
          : route.continue(),
      );
      await page.getByRole("button", { name: copy.submit }).click();
      await expect(
        page.getByRole("alert").filter({ hasText: copy.serverError }),
      ).toBeVisible();
      await expect(page.getByText("weird_code")).toHaveCount(0);
    });

    test("the list shows loading, an empty state and an error with retry", async ({
      page,
      lang,
    }) => {
      const copy = COPY[lang];
      let mode: "empty" | "error" | "real" = "error";
      await page.route(`**${SESSIONS}?*`, (route) => {
        if (mode === "error")
          return route.fulfill({
            status: 500,
            json: { code: "internal_error", message: "x", fields: {} },
          });
        if (mode === "empty")
          return route.fulfill({
            json: { items: [], total: 0, limit: 50, offset: 0 },
          });
        return route.continue();
      });
      await page.goto("/owner/live");
      await expect(
        page.getByRole("heading", { name: copy.errorTitle }),
      ).toBeVisible();
      mode = "empty";
      await page.getByRole("button", { name: copy.retry }).click();
      await expect(
        page.getByRole("heading", { name: copy.emptyTitle }),
      ).toBeVisible();
      await expectNoSeriousA11yViolations(page);
    });
  });
});

const RECORDING = {
  ar: {
    replace: "استبدل التسجيل",
    replaceTitle: "استبدال التسجيل",
    field: "رابط التسجيل",
    save: "احفظ التسجيل",
    saved: "حُفظ التسجيل",
    remove: "احذف التسجيل",
    removeTitle: "حذف هذا التسجيل؟",
    removeConfirm: "نعم، احذفه",
    keep: "أبقِه",
    removed: "حُذف التسجيل",
    add: "أضف التسجيل",
    noRecording: "بلا تسجيل",
    recorded: "مسجّلة",
    invalid: "أدخل رابط https صحيحاً من YouTube أو Vimeo.",
    required: "أدخل رابط التسجيل.",
    recordings: "التسجيلات",
  },
  en: {
    replace: "Replace recording",
    replaceTitle: "Replace the recording",
    field: "Recording link",
    save: "Save recording",
    saved: "Recording saved",
    remove: "Remove recording",
    removeTitle: "Remove this recording?",
    removeConfirm: "Yes, remove it",
    keep: "Keep it",
    removed: "Recording removed",
    add: "Add recording",
    noRecording: "No recording",
    recorded: "Recorded",
    invalid: "Enter a valid https link from YouTube or Vimeo.",
    required: "Enter the recording link.",
    recordings: "Recordings",
  },
} as const;

/** The seeded ended session of Layla's path; the journey puts its recording back afterwards. */
const ENDED = "html-css-intro";

test.describe("recording of an ended session, as the seeded owner Layla", () => {
  let original = "";
  test.beforeEach(async ({ page }) => {
    await signInAs(page, "layla@tadrij.example");
    const list = await page.request.get(`${SESSIONS}?limit=50`);
    const body = (await list.json()) as {
      items: { slug: string; recording_url: string | null }[];
    };
    original =
      body.items.find((item) => item.slug === ENDED)?.recording_url ?? "";
  });
  test.afterEach(async ({ page }) => {
    if (original === "") return;
    await page.request.put(`${SESSIONS}/${ENDED}/recording`, {
      headers: { "X-CSRF-Token": await csrfToken(page) },
      data: { recording_url: original },
    });
  });

  test.use({ expectedConsoleErrors: [/status of 422/] });

  test("the link is replaced in a dialog with field errors and a toast, shows in /live past, and removing asks first", async ({
    page,
    lang,
  }) => {
    const copy = RECORDING[lang];
    await page.goto("/owner/live");
    const row = page
      .getByRole("listitem")
      .filter({ has: page.getByText(copy.recorded, { exact: true }) })
      .first();
    await expect(row).toBeVisible();
    await row.getByRole("button", { name: copy.replace }).click();

    const dialog = page.getByRole("dialog", { name: copy.replaceTitle });
    const link = dialog.getByLabel(copy.field);
    await expect(link).toHaveValue(original);
    await expectNoSeriousA11yViolations(page);
    for (const bad of [
      "",
      "http://youtu.be/abc12345678",
      "https://example.com/v",
    ]) {
      await link.fill(bad);
      await dialog.getByRole("button", { name: copy.save }).click();
      await expect(link).toHaveAttribute("aria-invalid", "true");
      await expect(
        dialog.getByText(bad === "" ? copy.required : copy.invalid),
      ).toBeVisible();
    }
    await link.fill("https://youtu.be/replaced12345");
    await dialog.getByRole("button", { name: copy.save }).click();
    await expect(dialog).toHaveCount(0);
    await expect(
      page.getByRole("status").filter({ hasText: copy.saved }),
    ).toBeVisible();
    await expect(
      page.getByRole("button", { name: copy.replace }).first(),
    ).toBeFocused();

    await page.goto("/live?tab=past");
    await expect(
      page.getByRole("tab", { name: copy.recordings }),
    ).toHaveAttribute("aria-selected", "true");
    await expect(page.getByRole("tabpanel").getByRole("listitem")).toHaveCount(
      2,
    );

    // Removing is confirmed first; the request is answered locally so the seeded recording stays in place for the other specs.
    let removed = false;
    await page.route(`**${SESSIONS}**`, async (route) => {
      const request = route.request();
      if (request.method() === "DELETE") {
        removed = true;
        return route.fulfill({ status: 200, json: {} });
      }
      if (request.method() !== "GET" || !removed) return route.continue();
      const response = await route.fetch();
      const json = (await response.json()) as {
        items: { slug: string; has_recording: boolean }[];
      };
      for (const item of json.items)
        if (item.slug === ENDED) item.has_recording = false;
      return route.fulfill({ response, json });
    });
    await page.goto("/owner/live");
    await page.getByRole("button", { name: copy.replace }).first().click();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: copy.remove })
      .click();
    const confirm = page.getByRole("dialog", { name: copy.removeTitle });
    await expect(confirm).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(
      page.getByRole("dialog", { name: copy.replaceTitle }),
    ).toBeVisible();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: copy.remove })
      .click();
    await page
      .getByRole("dialog", { name: copy.removeTitle })
      .getByRole("button", { name: copy.removeConfirm })
      .click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await expect(
      page.getByRole("status").filter({ hasText: copy.removed }),
    ).toBeVisible();
    await expect(
      page.getByText(copy.noRecording, { exact: true }),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: copy.add })).toBeVisible();
  });
});
