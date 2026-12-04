/**
 * Journeys of an admin in the owner panel (admin-content feature admin-owner-panel), in Arabic and
 * English: Open editor from Paths and owners, the owner pages for that path, the back link, and the
 * states without or with a wrong `?path=`. Read only: nothing here changes the seed.
 */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const SLUG = "web-development";

const COPY = {
  ar: {
    pathsTitle: "المسارات والمالكون",
    chooseTitle: "اختر مساراً من المسارات والمالكون",
    noAccessTitle: "ليست لديك هذه اللوحة",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    editorHeading: "محرّر المسار",
    overviewHeading: "نظرة المالك",
    notFound: "This path does not exist.",
    ownerPanel: "لوحة المالك",
  },
  en: {
    pathsTitle: "Paths and owners",
    chooseTitle: "Choose a path from Paths and owners",
    noAccessTitle: "You do not have this panel",
    signInTitle: "Sign in to open your panel",
    editorHeading: "Path editor",
    overviewHeading: "Path owner overview",
    notFound: "This path does not exist.",
    ownerPanel: "Path owner panel",
  },
} as const;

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

/** Records every request to the owner's own path list, which an admin without the owner panel must never send. */
function watchOwnerPathList(page: Page): string[] {
  const seen: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname === "/api/owner/paths")
      seen.push(request.url());
  });
  return seen;
}

test("an admin opens the editor from Paths and owners, moves through the owner pages and goes back", async ({
  page,
  lang,
}: {
  page: Page;
  lang: Language;
}) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const rows = (
    (await (await page.request.get("/api/admin/paths?limit=50")).json()) as {
      items: { slug: string; title: Record<Language, string> }[];
    }
  ).items;
  const title = rows.find((row) => row.slug === SLUG)?.title[lang] ?? "";
  expect(title).not.toBe("");
  const ownerListRequests = watchOwnerPathList(page);

  await page.goto("/admin/paths");
  await page
    .getByRole("article", { name: new RegExp(title) })
    .getByRole("link")
    .first()
    .click();
  await expect(page).toHaveURL(inLanguage(`/owner/editor?path=${SLUG}`));
  await expect(page.getByRole("heading", { level: 1 })).toContainText(title);
  const bar = page.locator("header").first();
  await expect(
    bar.getByRole("link", { name: copy.pathsTitle }).first(),
  ).toHaveAttribute("href", inLanguage("/admin/paths"));
  await expect(bar.getByText(title)).toBeVisible();
  const side = page.getByRole("complementary").first();
  await expect(
    side
      .getByRole("link")
      .filter({ hasNot: page.locator("[aria-current]") })
      .first(),
  ).toHaveAttribute("href", /\?path=web-development$/);
  await expect(side.locator("[aria-current='page']")).toHaveAttribute(
    "href",
    inLanguage(`/owner/editor?path=${SLUG}`),
  );
  await expectNoSeriousA11yViolations(page);

  await side.locator(`a[href="${inLanguage(`/owner/students?path=${SLUG}`)}"]`).click();
  await expect(page).toHaveURL(inLanguage(`/owner/students?path=${SLUG}`));
  await expect(page.getByRole("table")).toBeVisible();
  await page.goto(`/owner?path=${SLUG}`);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await page.goto(`/owner/contributions?path=${SLUG}`);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("link", { name: copy.pathsTitle }).first().click();
  await expect(page).toHaveURL(inLanguage("/admin/paths"));
  expect(ownerListRequests).toEqual([]);
});

test("an admin without or with a malformed ?path= is offered Paths and owners", async ({
  page,
  lang,
}: {
  page: Page;
  lang: Language;
}) => {
  const copy = COPY[lang];
  await signInAs(page, "muna@tadrij.example");
  const ownerListRequests = watchOwnerPathList(page);
  for (const address of ["/owner", "/owner/editor?path=Not%20A%20Slug"]) {
    await page.goto(address);
    await expect(
      page.getByRole("heading", { name: copy.chooseTitle }),
    ).toBeVisible();
    await expect(
      page.getByRole("main").getByRole("link", { name: copy.pathsTitle }),
    ).toHaveAttribute("href", inLanguage("/admin/paths"));
  }
  await expectNoSeriousA11yViolations(page);
  expect(ownerListRequests).toEqual([]);
});

test.describe("an unknown path", () => {
  test.use({ expectedConsoleErrors: [/status of 404/] });

  test("an unknown well-formed slug shows the error state with the server message", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    await signInAs(page, "muna@tadrij.example");
    await page.goto("/owner/editor?path=no-such-path");
    await expect(page.getByText(copy.notFound)).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });
});

for (const [who, email] of [
  ["a visitor", null],
  ["a student", "nour@tadrij.example"],
] as const) {
  test(`${who} still gets the panel guard on an owner page`, async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    if (email) await signInAs(page, email);
    await page.goto(`/owner/editor?path=${SLUG}`);
    await expect(
      page.getByRole("heading", {
        name: email ? copy.noAccessTitle : copy.signInTitle,
      }),
    ).toBeVisible();
  });
}
