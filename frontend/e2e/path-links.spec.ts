/** Journeys of the Path editor "Path links" tab (path-editor feature path-links) in Arabic and English, as the seeded path owners. */
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "ادخل",
    add: "+ أضف رابطاً أو زراً",
    saved: "تم الحفظ",
    blocked: "لم يُحفظ بعد",
    textAr: "نص الزر (بالعربية)",
    textEn: "نص الزر (بالإنجليزية)",
    url: "الرابط",
    kind: "النوع",
    row: (n: number) => `الرابط ${n}`,
    up: (n: number) => `انقل الرابط ${n} للأعلى`,
    remove: (n: number) => `احذف الرابط ${n}`,
    mismatch: "هذا الرابط لا يطابق النوع المختار",
    preview: "أزرار المعاينة",
    empty: "زر بلا نص",
  },
  en: {
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    add: "+ Add a link or button",
    saved: "Saved",
    blocked: "Not saved yet",
    textAr: "Button text (Arabic)",
    textEn: "Button text (English)",
    url: "Link",
    kind: "Type",
    row: (n: number) => `Link ${n}`,
    up: (n: number) => `Move link ${n} up`,
    remove: (n: number) => `Remove link ${n}`,
    mismatch: "This link does not belong to the chosen type",
    preview: "Preview buttons",
    empty: "Button without text",
  },
} as const;

async function signIn(
  page: Page,
  lang: Language,
  email: string,
): Promise<void> {
  const copy = COPY[lang];
  await page.goto("/sign-in");
  await page.getByLabel(copy.email).fill(email);
  await page
    .getByLabel(copy.password)
    .fill(process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password");
  await page
    .getByRole("main")
    .getByRole("button", { name: copy.signIn, exact: true })
    .click();
  await expect(page).not.toHaveURL(/sign-in/);
}

interface SavedLink {
  kind: string;
  label: { ar: string; en: string };
  url: string;
}

async function savedLinks(page: Page): Promise<SavedLink[]> {
  const overview = await (
    await page.request.get("/api/owner/paths/data-analysis/editor")
  ).json();
  return overview.links as SavedLink[];
}

/** Puts the path's links back as they were, whatever state the journey stopped in. */
async function restoreLinks(page: Page, links: SavedLink[]): Promise<void> {
  const { token } = await (await page.request.get("/api/csrf")).json();
  const response = await page.request.put(
    "/api/owner/paths/data-analysis/links",
    { headers: { "X-CSRF-Token": token }, data: { links } },
  );
  if (!response.ok())
    throw new Error(`restoring the path links failed: ${response.status()}`);
  expect(await savedLinks(page)).toEqual(links);
}

/** The links Sara's path had before the write journey; set by the journey, put back after it. */
let originalLinks: SavedLink[] | null = null;

test.afterEach(async ({ page }) => {
  if (originalLinks === null) return;
  const links = originalLinks;
  originalLinks = null;
  await restoreLinks(page, links);
});

// Edits Sara's path (no other journey asserts its links) and afterEach restores them. Only the
// English run writes: the paths are shared by both runs, and a second writer would race it.
// Arabic is covered by the read-only render check below.
test("the owner adds, fixes, reorders and removes links, and a visitor sees them", async ({
  page,
  lang,
}) => {
  test.skip(lang !== "en", "one run writes; Arabic is covered read-only");
  const copy = COPY[lang];
  await signIn(page, lang, "sara@tadrij.example");
  {
    const original = await savedLinks(page);
    originalLinks = original;
    const first = original.length;
    const mine = `Community ${lang}`;
    const minePath = `https://discord.gg/${lang}-community`;
    {
      await page.goto("/owner/editor?tab=links");
      const saved = page.getByRole("status").filter({ hasText: copy.saved });
      await expect(
        page.getByRole("tab", { name: new RegExp(String(first)) }),
      ).toHaveAttribute("aria-selected", "true");

      await page.getByRole("button", { name: copy.add }).click();
      const row = page.getByRole("group", {
        name: copy.row(first + 1),
        exact: true,
      });
      await expect(
        row.getByRole("textbox", { name: copy.textAr }),
      ).toBeFocused();
      await row
        .getByRole("combobox", { name: copy.kind })
        .selectOption("discord");
      await row.getByRole("textbox", { name: copy.textAr }).fill("مجتمع");
      await row.getByRole("textbox", { name: copy.textEn }).fill(mine);
      // A host of another kind is refused on the client and nothing is sent.
      await row
        .getByRole("textbox", { name: copy.url, exact: true })
        .fill("https://t.me/tadrij");
      await expect(
        row.getByRole("textbox", { name: copy.url, exact: true }),
      ).toHaveAttribute("aria-invalid", "true");
      await expect(row.getByText(copy.mismatch)).toBeVisible();
      await expect(
        page.getByRole("status").filter({ hasText: copy.blocked }),
      ).toBeVisible();
      expect(await savedLinks(page)).toHaveLength(first);

      await row
        .getByRole("textbox", { name: copy.url, exact: true })
        .fill(minePath);
      await expect(saved).toBeVisible();
      await expect(
        page.getByRole("tab", { name: new RegExp(String(first + 1)) }),
      ).toBeVisible();

      // Moving it first makes it the filled button of the preview.
      for (let at = first + 1; at > 1; at -= 1) {
        await page.getByRole("button", { name: copy.up(at) }).click();
      }
      await expect(
        page
          .getByRole("list", { name: copy.preview })
          .getByRole("listitem")
          .first(),
      ).toContainText(lang === "ar" ? "مجتمع" : mine);
      await expect(
        page.getByRole("button", { name: copy.up(1) }),
      ).toBeDisabled();
      await expect(saved).toBeVisible();
      await expectNoSeriousA11yViolations(page);

      await page.reload();
      await expect(
        page
          .getByRole("group", { name: copy.row(1), exact: true })
          .getByRole("textbox", { name: copy.textEn }),
      ).toHaveValue(mine);
      const map = await (
        await page.request.get("/api/paths/data-analysis/map")
      ).json();
      expect(map.links[0].url).toBe(minePath);

      await page.getByRole("button", { name: copy.remove(1) }).click();
      await expect(saved).toBeVisible();
      expect(await savedLinks(page)).toEqual(original);
    }
  }
});

test("the owner reads the links tab in Arabic, right to left", async ({
  page,
  lang,
}) => {
  test.skip(lang !== "ar", "the English run writes and reads in English");
  await signIn(page, lang, "sara@tadrij.example");
  await page.goto("/owner/editor?tab=links");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(
    page
      .getByRole("group", { name: COPY.ar.row(1), exact: true })
      .getByRole("textbox", { name: COPY.ar.textAr }),
  ).toHaveValue("أمثلة المسار على GitHub");
  await expect(page.getByRole("button", { name: COPY.ar.add })).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("the links tab fits a phone without sideways page scroll", async ({
  page,
  lang,
}) => {
  await signIn(page, lang, "layla@tadrij.example");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/owner/editor?tab=links");
  await expect(
    page.getByRole("group", { name: COPY[lang].row(1), exact: true }),
  ).toBeVisible();
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
  await expectNoSeriousA11yViolations(page);
});
