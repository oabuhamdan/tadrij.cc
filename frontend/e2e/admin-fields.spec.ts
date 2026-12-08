/**
 * Journeys of "Manage fields" on the admin Paths screen (any-field feature fields), in Arabic and
 * English. The add, rename, reorder and delete journey works only on a field it creates and
 * deletes it again (also when it fails), so the seeded fields other specs read stay as they are.
 */
import type { Page } from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  test,
  type Language,
} from "./fixtures";

const COPY = {
  ar: {
    manage: "إدارة المجالات",
    dialog: "المجالات",
    nameAr: "الاسم بالعربية",
    nameEn: "الاسم بالإنجليزية",
    add: "أضف مجالاً",
    required: "هذا الحقل مطلوب.",
    save: "احفظ الاسم",
    rename: (name: string) => `أعد التسمية: ${name}`,
    del: (name: string) => `احذف: ${name}`,
    confirm: (name: string) => `احذف نهائياً: ${name}`,
    up: (name: string) => `انقل للأعلى: ${name}`,
    down: (name: string) => `انقل للأسفل: ${name}`,
    inUse: /ما زالت في هذا المجال مسارات أو مدرّبون/,
    added: (name: string) => `أُضيف المجال: ${name}`,
    deleted: (name: string) => `حُذف المجال: ${name}`,
    emptyTitle: "لا مجالات بعد",
    errorTitle: "تعذّر تحميل المجالات",
    retry: "أعد المحاولة",
    createTitle: "مسار جديد",
    fieldLabel: "المجال",
    pickField: "اختر مجالاً",
    createSave: "أنشئ مسودة",
    titleAr: "العنوان بالعربية",
    titleEn: "العنوان بالإنجليزية",
    summaryAr: "الملخّص بالعربية",
    summaryEn: "الملخّص بالإنجليزية",
    chooseField: "اختر مجالاً.",
    settings: "احفظ التغييرات",
  },
  en: {
    manage: "Manage fields",
    dialog: "Fields",
    nameAr: "Name in Arabic",
    nameEn: "Name in English",
    add: "Add field",
    required: "This field is required.",
    save: "Save name",
    rename: (name: string) => `Rename: ${name}`,
    del: (name: string) => `Delete: ${name}`,
    confirm: (name: string) => `Delete for good: ${name}`,
    up: (name: string) => `Move up: ${name}`,
    down: (name: string) => `Move down: ${name}`,
    inUse: /This field still has paths or trainers/,
    added: (name: string) => `Field added: ${name}`,
    deleted: (name: string) => `Field deleted: ${name}`,
    emptyTitle: "No fields yet",
    errorTitle: "Fields could not load",
    retry: "Try again",
    createTitle: "New path",
    fieldLabel: "Field",
    pickField: "Choose a field",
    createSave: "Create draft",
    titleAr: "Title in Arabic",
    titleEn: "Title in English",
    summaryAr: "Summary in Arabic",
    summaryEn: "Summary in English",
    chooseField: "Choose a field.",
    settings: "Save changes",
  },
} as const;

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

interface FieldRow {
  slug: string;
  name: { ar: string; en: string };
  path_count: number;
  trainer_count: number;
}

async function signInAsAdmin(page: Page): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email: "muna@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

async function adminFields(page: Page): Promise<FieldRow[]> {
  return (
    (await (await page.request.get("/api/admin/fields?limit=100")).json()) as {
      items: FieldRow[];
    }
  ).items;
}

/** Removes the journey's own fields by English name, so a failed run leaves nothing behind. */
async function removeFieldsNamed(
  page: Page,
  ...names: string[]
): Promise<void> {
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  for (const field of await adminFields(page)) {
    if (!names.includes(field.name.en)) continue;
    await page.request.delete(`/api/admin/fields/${field.slug}`, {
      headers: { "X-CSRF-Token": csrf.token },
    });
  }
}

test.describe("a field in use", () => {
  test.use({ expectedConsoleErrors: [/status of 409/] });

  test("an admin adds, renames and deletes a field, and a used field refuses deletion", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    const english = `E2E Field ${lang}`;
    const renamed = `E2E Field renamed ${lang}`;
    const arabic = lang === "ar" ? "مجال اختباري عربي" : "مجال اختباري إنجليزي";
    await signInAsAdmin(page);
    try {
      const before = await adminFields(page);
      const used = before.find(
        (field) => field.path_count > 0 || field.trainer_count > 0,
      ) as FieldRow;
      await page.goto("/admin/paths");
      const opener = page.getByRole("button", { name: copy.manage });
      await opener.click();
      const dialog = page.getByRole("dialog", { name: copy.dialog });
      await expect(
        dialog.getByRole("button", { name: copy.rename(used.name[lang]) }),
      ).toBeVisible();
      await expectNoSeriousA11yViolations(page);

      await dialog.getByRole("button", { name: copy.add }).click();
      await expect(dialog.getByText(copy.required)).toHaveCount(2);
      await dialog.getByLabel(copy.nameAr).fill(arabic);
      await dialog.getByLabel(copy.nameEn).fill(english);
      await dialog.getByRole("button", { name: copy.add }).click();
      const name = lang === "ar" ? arabic : english;
      await expect(page.getByText(copy.added(name))).toBeVisible();
      await expect(
        dialog.getByRole("button", { name: copy.rename(name) }),
      ).toBeVisible();

      await dialog.getByRole("button", { name: copy.rename(name) }).click();
      // In rename mode a row shows inputs instead of text, so it is found by its own English name input.
      const row = dialog.getByRole("listitem").filter({
        has: page.locator(`#field-e2e-field-${lang}-en`),
      });
      await row.getByLabel(copy.nameEn).fill(renamed);
      await row.getByRole("button", { name: copy.save }).click();
      const shown = lang === "ar" ? arabic : renamed;
      await expect(
        dialog.getByRole("button", { name: copy.rename(shown) }),
      ).toBeVisible();

      const usedName = used.name[lang];
      await dialog.getByRole("button", { name: copy.del(usedName) }).click();
      await dialog
        .getByRole("button", { name: copy.confirm(usedName) })
        .click();
      await expect(dialog.getByText(copy.inUse)).toBeVisible();
      expect(
        (await adminFields(page)).some((field) => field.slug === used.slug),
      ).toBe(true);
      await expectNoSeriousA11yViolations(page);

      await dialog.getByRole("button", { name: copy.del(shown) }).click();
      await dialog.getByRole("button", { name: copy.confirm(shown) }).click();
      await expect(page.getByText(copy.deleted(shown))).toBeVisible();
      await expect(
        dialog.getByRole("button", { name: copy.rename(shown) }),
      ).toHaveCount(0);

      await page.keyboard.press("Escape");
      await expect(dialog).toBeHidden();
      await expect(opener).toBeFocused();
    } finally {
      await removeFieldsNamed(page, english, renamed);
    }
  });
});

test("up and down send the new positions of the rows that moved", async ({
  page,
  lang,
}: {
  page: Page;
  lang: Language;
}) => {
  const copy = COPY[lang];
  await signInAsAdmin(page);
  const row = (slug: string, order: number) => ({
    slug,
    name: { ar: `مجال ${slug}`, en: `Field ${slug}` },
    display_order: order,
    path_count: 0,
    draft_path_count: 0,
    trainer_count: 0,
  });
  const rows = [row("one", 1), row("two", 2), row("three", 3)];
  const sent: { slug: string; body: unknown }[] = [];
  await page.route("**/api/admin/fields?*", (route) =>
    route.fulfill({ json: { items: rows, total: 3, limit: 100, offset: 0 } }),
  );
  await page.route("**/api/admin/fields/*", (route) => {
    if (route.request().method() !== "PATCH") return route.fallback();
    const slug = new URL(route.request().url()).pathname
      .split("/")
      .at(-1) as string;
    sent.push({ slug, body: route.request().postDataJSON() });
    return route.fulfill({ json: rows.find((item) => item.slug === slug) });
  });
  await page.goto("/admin/paths");
  await page.getByRole("button", { name: copy.manage }).click();
  const dialog = page.getByRole("dialog", { name: copy.dialog });
  await expect(
    dialog.getByRole("button", {
      name: copy.up(lang === "ar" ? "مجال one" : "Field one"),
    }),
  ).toBeDisabled();
  await expect(
    dialog.getByRole("button", {
      name: copy.down(lang === "ar" ? "مجال three" : "Field three"),
    }),
  ).toBeDisabled();
  await dialog
    .getByRole("button", {
      name: copy.up(lang === "ar" ? "مجال three" : "Field three"),
    })
    .click();
  await expect
    .poll(() => sent)
    .toEqual([
      { slug: "three", body: { display_order: 2 } },
      { slug: "two", body: { display_order: 3 } },
    ]);
});

test.describe("failures", () => {
  test.use({ expectedConsoleErrors: [/status of 500/] });

  test("the list shows empty and error states with retry", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    await signInAsAdmin(page);
    let failing = true;
    await page.route("**/api/admin/fields?*", (route) =>
      failing
        ? route.fulfill({
            status: 500,
            json: { code: "internal_error", message: "x", fields: {} },
          })
        : route.fulfill({
            json: { items: [], total: 0, limit: 100, offset: 0 },
          }),
    );
    await page.goto("/admin/paths");
    await page.getByRole("button", { name: copy.manage }).click();
    const dialog = page.getByRole("dialog", { name: copy.dialog });
    await expect(
      dialog.getByRole("heading", { name: copy.errorTitle }),
    ).toBeVisible();
    failing = false;
    await dialog.getByRole("button", { name: copy.retry }).click();
    await expect(
      dialog.getByRole("heading", { name: copy.emptyTitle }),
    ).toBeVisible();
  });
});

test.describe("server field errors", () => {
  test.use({ expectedConsoleErrors: [/status of 422/] });

  test("the create dialog requires a field and sends its slug; the settings dialog changes it", async ({
    page,
    lang,
  }: {
    page: Page;
    lang: Language;
  }) => {
    const copy = COPY[lang];
    await signInAsAdmin(page);
    const fields = await adminFields(page);
    // A seeded field, never one another journey creates and deletes at the same time.
    const target = fields.find(
      (row) => row.slug === "mechanical-engineering",
    ) as FieldRow;
    let created: Record<string, unknown> | null = null;
    let patched: Record<string, unknown> | null = null;
    await page.route("**/api/admin/paths", (route) => {
      if (route.request().method() !== "POST") return route.fallback();
      created = route.request().postDataJSON() as Record<string, unknown>;
      return route.fulfill({
        status: 422,
        json: {
          code: "validation_error",
          message: "x",
          fields: { field: "invalid_choice" },
        },
      });
    });
    await page.route("**/api/admin/paths/web-development", (route) => {
      if (route.request().method() !== "PATCH") return route.fallback();
      patched = route.request().postDataJSON() as Record<string, unknown>;
      return route.fulfill({
        status: 422,
        json: {
          code: "validation_error",
          message: "x",
          fields: { field: "invalid_choice" },
        },
      });
    });
    await page.goto("/admin/paths");

    await page
      .getByRole("button", {
        name: lang === "ar" ? "+ مسار جديد" : "+ New path",
      })
      .click();
    const dialog = page.getByRole("dialog", { name: copy.createTitle });
    await dialog.getByLabel(copy.titleAr).fill("مسار");
    await dialog.getByLabel(copy.titleEn).fill("Path");
    await dialog.getByLabel(copy.summaryAr).fill("وصف");
    await dialog.getByLabel(copy.summaryEn).fill("About");
    await dialog.getByRole("button", { name: copy.createSave }).click();
    await expect(dialog.getByText(copy.chooseField)).toBeVisible();
    expect(created).toBeNull();
    await expectNoSeriousA11yViolations(page);
    await dialog
      .getByLabel(copy.fieldLabel, { exact: true })
      .selectOption(target.slug);
    await dialog.getByRole("button", { name: copy.createSave }).click();
    await expect.poll(() => created).toMatchObject({ field: target.slug });
    await expect(
      dialog.getByText(/./).filter({
        hasText:
          lang === "ar" ? "هذا المجال غير متاح" : "That field is not available",
      }),
    ).toBeVisible();
    await page.keyboard.press("Escape");

    const card = page.getByRole("article").first();
    await expect(card).toContainText(copy.fieldLabel);
    await card.getByRole("button", { name: lang === "ar" ? /^الإعدادات: / : /^Settings: / }).click();
    const settings = page.getByRole("dialog").last();
    await settings
      .getByLabel(copy.fieldLabel, { exact: true })
      .selectOption(target.slug);
    await settings.getByRole("button", { name: copy.settings }).click();
    await expect.poll(() => patched).toEqual({ field: target.slug });
    await expect(
      settings.getByText(
        lang === "ar" ? "هذا المجال غير متاح" : "That field is not available",
      ),
    ).toBeVisible();
  });
});
