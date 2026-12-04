/**
 * Journeys of the review decisions (review feature review-decide) in Arabic and English. Each
 * language decides only rows it sends itself (unique titles, a throw-away author): English works
 * Sara's `data-analysis` queue, which no other journey reads, so it can finish it; Arabic works
 * Layla's `web-development` queue and leaves its seeded rows alone. */
import { randomUUID } from "node:crypto";
import { expect as pwExpect, type APIRequestContext, type Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
    queue: "قائمة المراجعة",
    note: /سبب القرار/,
    required: "اكتب السبب: سيقرؤه صاحب المساهمة.",
    changes: /^اطلب تعديلاً/,
    accept: /^اقبل/,
    decline: /^لا يناسب المسار/,
    undo: "تراجع",
    snoozed: /مؤجّلة/,
    done: /تمّت/,
    waiting: /بانتظارك/,
    allDone: "صندوقك فارغ",
    seeAccepted: "شاهد المقبول على الموقع",
    handled: "سبق أن عولجت",
    asked: /طُلب تعديل من/,
    accepted: /قُبلت وستظهر في الموضوع باسم/,
  },
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    queue: "Review queue",
    note: /Reason for the decision/,
    required: "Write a reason: the author will read it.",
    changes: /^Ask for changes/,
    accept: /^Accept/,
    decline: /^Does not fit the path/,
    undo: "Undo",
    snoozed: /Snoozed/,
    done: /Done/,
    waiting: /Waiting/,
    allDone: "Your inbox is empty",
    seeAccepted: "See accepted ones on the site",
    handled: "Already handled",
    asked: /Changes asked from/,
    accepted: /Accepted, it will appear in the topic under/,
  },
} as const;

/** Where each language's journey runs: the owner who signs in and the path they own. */
const OWNERS = {
  ar: { email: "layla@tadrij.example", path: "web-development" },
  en: { email: "sara@tadrij.example", path: "data-analysis" },
} as const;

const AUTHOR = "E2E Contributor";

interface Sent {
  topic: string;
  titles: string[];
}

/** A throw-away learner sends one suggestion per title to the first topic of `path` that offers a level. */
async function sendSuggestions(request: APIRequestContext, path: string, labels: string[]): Promise<Sent> {
  const token = async (): Promise<string> => ((await (await request.get("/api/csrf")).json()) as { token: string }).token;
  const created = await request.post("/api/auth/sign-up", {
    headers: { "X-CSRF-Token": await token() },
    data: { display_name: AUTHOR, email: `author-${randomUUID()}@mail.example`, password: `pw-${randomUUID()}` },
  });
  pwExpect(created.status()).toBe(201);
  const targets = (await (await request.get("/api/contributions/targets")).json()) as {
    slug: string;
    topics: { slug: string; available_levels: number[] }[];
  }[];
  const topic = targets.find((target) => target.slug === path)?.topics.find((candidate) => candidate.available_levels.length > 0);
  if (!topic) throw new Error(`no topic with a level in ${path}`);
  const titles: string[] = [];
  for (const label of labels) {
    const title = `${label} ${randomUUID().slice(0, 8)}`;
    const sent = await request.post(`/api/paths/${path}/topics/${topic.slug}/contributions`, {
      headers: { "X-CSRF-Token": await token() },
      data: {
        kind: "article",
        depth: topic.available_levels[0],
        title,
        url: `https://example.org/e2e/${randomUUID()}`,
        reason: "Useful for this topic",
      },
    });
    pwExpect(sent.status()).toBe(201);
    titles.push(title);
  }
  return { topic: topic.slug, titles };
}

async function signIn(page: Page, lang: Language, email: string): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page.getByLabel(copy.password).fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page.getByRole("main").getByRole("button", { name: copy.signIn, exact: true }).click();
  await expect(page).not.toHaveURL(/sign-in/);
}

test.use({ expectedConsoleErrors: [/status of 409/] });

test("the owner asks for changes, undoes, declines, accepts, snoozes, marks a duplicate and meets a conflict", async ({
  page,
  lang,
  playwright,
  baseURL,
}) => {
  test.setTimeout(90_000);
  const copy = COPY[lang];
  const owner = OWNERS[lang];
  const author = await playwright.request.newContext({ baseURL: baseURL ?? "" });
  const { topic, titles } = await sendSuggestions(author, owner.path, ["Edit-me", "Publish-me", "Later-one", "Copy-of", "Conflict-row"]);
  const [changes, accept, snooze, duplicate, conflict] = titles as [string, string, string, string, string];
  await author.dispose();

  await signIn(page, lang, owner.email);
  await page.goto("/owner/contributions");
  const list = page.getByRole("region", { name: copy.queue });
  const row = (title: string) => list.getByRole("button", { name: new RegExp(title) });
  const toast = page.getByRole("status").filter({ hasText: copy.undo });
  const noteField = page.getByLabel(copy.note);
  /** Opens a row and waits until the detail shows it, so a key goes to that row. */
  const open = async (title: string): Promise<void> => {
    await row(title).click();
    await expect(row(title)).toHaveAttribute("aria-current", "true");
  };

  // Ask for changes: the key `2` with no note only asks for the reason.
  await open(changes);
  await page.keyboard.press("2");
  await expect(noteField).toBeFocused();
  await expect(noteField).toHaveAttribute("aria-invalid", "true");
  await expect(page.getByText(copy.required)).toBeVisible();
  await expect(row(changes)).toBeVisible();
  await noteField.fill("Please add the chapter list");
  await expect(noteField).not.toHaveAttribute("aria-invalid", "true");
  await page.getByRole("button", { name: copy.changes }).click();
  await expect(toast.getByText(copy.asked)).toBeVisible();
  await expect(row(changes)).toHaveCount(0);

  // Undo from the toast puts it back and open; decline needs the note too.
  await toast.getByRole("button", { name: copy.undo }).click();
  await expect(row(changes)).toHaveAttribute("aria-current", "true");
  await page.getByRole("button", { name: copy.decline }).click();
  await expect(noteField).toHaveAttribute("aria-invalid", "true");
  await noteField.fill("Not for this path");
  await page.getByRole("button", { name: copy.decline }).click();
  await expect(row(changes)).toHaveCount(0);

  // Accept with a note, take it back with Z, accept again; the public card shows the note.
  await open(accept);
  const note = `Thanks ${randomUUID().slice(0, 8)}`;
  await noteField.fill(note);
  await page.getByRole("button", { name: copy.accept }).click();
  await expect(toast.getByText(copy.accepted)).toContainText(AUTHOR);
  await expect(row(accept)).toHaveCount(0);
  await page.keyboard.press("z");
  await expect(row(accept)).toBeVisible();
  await open(accept);
  await noteField.fill(note);
  await page.getByRole("button", { name: copy.accept }).click();
  await expect(row(accept)).toHaveCount(0);

  // Later (H) moves a row to Snoozed; duplicate (3) to Done.
  await open(snooze);
  await page.keyboard.press("h");
  await expect(row(snooze)).toHaveCount(0);
  await open(duplicate);
  await page.keyboard.press("3");
  await expect(row(duplicate)).toHaveCount(0);

  await list.getByRole("tab", { name: copy.snoozed }).click();
  await expect(list.getByText(snooze)).toBeVisible();
  await list.getByRole("tab", { name: copy.done }).click();
  for (const title of [changes, accept, duplicate]) await expect(list.getByText(title)).toBeVisible();

  // The public card of the accepted one carries the owner's note.
  await page.goto(`/roadmaps/${owner.path}/contributions?topic=${topic}`);
  const card = page.getByRole("link", { name: accept });
  await expect(card).toBeVisible();
  await expect(page.getByText(note)).toBeVisible();

  // An answer given elsewhere meanwhile (409) shows "Already handled"; then it goes through.
  await page.goto("/owner/contributions");
  await open(conflict);
  await page.route("**/review/*/decision", (route) =>
    route.fulfill({ status: 409, json: { code: "not_waiting", message: "x", fields: {} } }),
  );
  await page.keyboard.press("3");
  await expect(page.getByText(copy.handled)).toBeVisible();
  await page.unroute("**/review/*/decision");
  await page.keyboard.press("3");
  await expect(row(conflict)).toHaveCount(0);

  // English alone owns its path's queue, so it can finish it.
  if (lang === "en") {
    await page.goto("/owner/contributions");
    await expect(page.getByRole("heading", { name: copy.allDone })).toBeVisible();
    await expect(page.getByRole("link", { name: copy.seeAccepted })).toHaveAttribute("href", inLanguage(`/roadmaps/${owner.path}/contributions`));
    await expectNoSeriousA11yViolations(page);
  }
});
