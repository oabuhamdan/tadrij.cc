/** Journeys of the design system on the preview page (spec feature 1), in Arabic and English. */
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const PREVIEW = "/design-system";
const DIR: Record<Language, string> = { ar: "rtl", en: "ltr" };

/** The page's copy in each language, from the design system and design-preview string files. */
const COPY = {
  ar: {
    title: "نظام التصميم",
    skip: "انتقل إلى المحتوى",
    showToast: "اعرض إشعاراً",
    showUndo: "اعرض إشعاراً مع تراجع",
    saved: "تم الحفظ.",
    target: "هدفك الآن: الإتقان. يمكنك تغييره في أي وقت.",
    undo: "تراجع",
    dismiss: "إخفاء",
    undone: "مرات الضغط على «تراجع»: 1",
    openDialog: "افتح نافذة الحوار",
    dialog: "غيّر هدفك",
    close: "إغلاق",
    done: "تم",
    saveDraft: "احفظ مسودة",
    draftSaved: "حُفظت المسودة.",
    fieldLabel: "عنوان المصدر",
    submit: "افحص النموذج",
    missing: "هذا الحقل مطلوب.",
    hint: "حتى 120 حرفاً.",
    alertError: "تعذّر حفظ التغيير.",
    retry: "أعد المحاولة",
    retried: "مرات الضغط على «أعد المحاولة»: 2",
    loading: "جارٍ التحميل…",
    primary: "ابدأ مسارك مجاناً",
  },
  en: {
    title: "Design system",
    skip: "Skip to content",
    showToast: "Show toast",
    showUndo: "Show toast with Undo",
    saved: "Saved.",
    target: "Your target is now Mastery. You can change it anytime.",
    undo: "Undo",
    dismiss: "Dismiss",
    undone: "Undo presses: 1",
    openDialog: "Open dialog",
    dialog: "Change your target",
    close: "Close",
    done: "Done",
    saveDraft: "Save a draft",
    draftSaved: "Draft saved.",
    fieldLabel: "Resource title",
    submit: "Check the form",
    missing: "This field is required.",
    hint: "Up to 120 characters.",
    alertError: "We could not save your change.",
    retry: "Try again",
    retried: "Try again presses: 2",
    loading: "Loading…",
    primary: "Start your path for free",
  },
} as const;

test("the preview page is in the page language, accessible and uses the bundled fonts", async ({ page, lang, baseURL }) => {
  const fontOrigins: string[] = [];
  page.on("request", (request) => {
    if (request.resourceType() === "font") fontOrigins.push(new URL(request.url()).origin);
  });
  await page.goto(PREVIEW);
  await expect(page.locator("html")).toHaveAttribute("dir", DIR[lang]);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(COPY[lang].title);
  await expectNoSeriousA11yViolations(page);

  const loaded = await page.evaluate(async () => {
    await document.fonts.ready;
    return [...document.fonts].filter((face) => face.status === "loaded").map((face) => face.family.replaceAll('"', ""));
  });
  expect(loaded).toContain("IBM Plex Sans");
  if (lang === "ar") expect(loaded).toContain("IBM Plex Sans Arabic");
  await expect(page.locator("body")).toHaveCSS("font-family", /^"IBM Plex Sans", "IBM Plex Sans Arabic"/);
  expect(fontOrigins.length).toBeGreaterThan(0);
  expect(new Set(fontOrigins)).toEqual(new Set([new URL(baseURL ?? "").origin]));
});

test("every control is reachable by keyboard with the visible focus ring", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(COPY[lang].title);
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: COPY[lang].skip });
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();

  const reached: string[] = [];
  for (let step = 0; step < 40; step += 1) {
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const element = document.activeElement as HTMLElement | null;
      if (!element || element === document.body) return null;
      return {
        name: element.getAttribute("aria-label") ?? element.textContent?.trim() ?? "",
        outline: getComputedStyle(element).outlineStyle,
      };
    });
    if (!focused) break;
    expect(focused.outline, `focus ring on "${focused.name}"`).toBe("solid");
    reached.push(focused.name);
  }
  for (const name of [COPY[lang].primary, COPY[lang].showUndo, COPY[lang].openDialog, COPY[lang].submit, COPY[lang].retry]) {
    expect(reached).toContain(name);
  }
});

test("the forward arrow points the reading direction's way", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  const arrow = page.getByRole("link", { name: COPY[lang].primary }).locator("svg");
  await expect(arrow).toHaveCSS("transform", lang === "ar" ? "none" : "matrix(-1, 0, 0, 1, 0, 0)");
});

test("a toast with Undo is announced, Undo runs its action and closes it", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  const region = page.getByRole("status").filter({ hasText: COPY[lang].target });
  await page.getByRole("button", { name: COPY[lang].showUndo }).click();
  await expect(region).toHaveAttribute("aria-live", "polite");
  await region.getByRole("button", { name: COPY[lang].undo }).click();
  await expect(page.getByTestId("undo-count")).toHaveText(COPY[lang].undone);
  await expect(page.getByText(COPY[lang].target)).toHaveCount(0);
});

test("a toast closes with Escape from inside it", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  await page.getByRole("button", { name: COPY[lang].showUndo }).click();
  await page.getByRole("button", { name: COPY[lang].dismiss }).focus();
  await page.keyboard.press("Escape");
  await expect(page.getByText(COPY[lang].target)).toHaveCount(0);
});

test("a plain toast waits while hovered and disappears after its time", async ({ page, lang }) => {
  test.setTimeout(30_000);
  await page.goto(PREVIEW);
  await page.getByRole("button", { name: COPY[lang].showToast, exact: true }).click();
  const toast = page.getByText(COPY[lang].saved);
  await expect(toast).toBeVisible();
  await toast.hover();
  await page.waitForTimeout(6000);
  await expect(toast).toBeVisible();
  await page.mouse.move(0, 0);
  await expect(toast).toHaveCount(0, { timeout: 7000 });
});

test("a toast with Undo stays 8 seconds and waits while focus is inside it", async ({ page, lang }) => {
  test.setTimeout(45_000);
  await page.goto(PREVIEW);
  const showUndo = page.getByRole("button", { name: COPY[lang].showUndo });
  const toast = page.getByText(COPY[lang].target);
  await showUndo.click();
  await page.waitForTimeout(6500);
  await expect(toast).toBeVisible();
  await expect(toast).toHaveCount(0, { timeout: 3000 });

  await showUndo.click();
  await page.getByRole("button", { name: COPY[lang].undo, exact: true }).focus();
  await page.waitForTimeout(9000);
  await expect(toast).toBeVisible();
  await showUndo.focus();
  await expect(toast).toHaveCount(0, { timeout: 10_000 });
});

test("a toast raised inside an open dialog can be used, and Escape closes only the toast", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  await page.getByRole("button", { name: COPY[lang].openDialog }).click();
  const dialog = page.getByRole("dialog", { name: COPY[lang].dialog });
  const save = dialog.getByRole("button", { name: COPY[lang].saveDraft });
  await save.click();
  await expect(dialog.getByRole("status").filter({ hasText: COPY[lang].draftSaved })).toBeVisible();
  await dialog.getByRole("button", { name: COPY[lang].undo }).click();
  await expect(page.getByTestId("modal-undo-count")).toHaveText(COPY[lang].undone);
  await expect(page.getByText(COPY[lang].draftSaved)).toHaveCount(0);

  await save.click();
  await dialog.getByRole("button", { name: COPY[lang].dismiss }).focus();
  await page.keyboard.press("Escape");
  await expect(page.getByText(COPY[lang].draftSaved)).toHaveCount(0);
  await expect(dialog).toBeVisible();
});

test("the dialog takes focus, keeps Tab inside, closes on Escape and returns focus", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  const opener = page.getByRole("button", { name: COPY[lang].openDialog });
  await opener.focus();
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("dialog", { name: COPY[lang].dialog });
  await expect(dialog).toBeVisible();
  const close = dialog.getByRole("button", { name: COPY[lang].close });
  const save = dialog.getByRole("button", { name: COPY[lang].saveDraft });
  const done = dialog.getByRole("button", { name: COPY[lang].done });
  await expect(close).toBeFocused();
  await expect(page.locator("html")).toHaveCSS("overflow", "hidden");
  await page.keyboard.press("Tab");
  await expect(save).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(done).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(close).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(done).toBeFocused();
  await expectNoSeriousA11yViolations(page);
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(opener).toBeFocused();
  await expect(page.locator("html")).not.toHaveCSS("overflow", "hidden");
});

test("a field error is tied to its control", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  const field = page.getByRole("textbox", { name: COPY[lang].fieldLabel, exact: true });
  await expect(field).toHaveAccessibleName(COPY[lang].fieldLabel);
  await expect(field).not.toHaveAttribute("aria-invalid");
  await expect(field).toHaveAttribute("required");
  await page.getByRole("button", { name: COPY[lang].submit }).click();
  await expect(field).toHaveAttribute("aria-invalid", "true");
  await expect(field).toHaveAccessibleDescription(`${COPY[lang].missing} ${COPY[lang].hint}`);
  await field.fill("Closures");
  await expect(field).not.toHaveAttribute("aria-invalid");
});

test("alerts, loading, empty and error states", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  await expect(page.getByRole("alert").filter({ hasText: COPY[lang].alertError })).toBeVisible();
  await expect(page.locator("[aria-busy='true']")).toHaveCount(1);
  await expect(page.getByRole("status").filter({ hasText: COPY[lang].loading })).toBeVisible({ timeout: 4000 });
  const retry = page.getByRole("button", { name: COPY[lang].retry });
  await retry.click();
  await retry.click();
  await expect(page.getByTestId("retry-count")).toHaveText(COPY[lang].retried);
});

test.describe("hover lift", () => {
  test("a card lifts 4px on hover", async ({ page }) => {
    await page.goto(PREVIEW);
    const card = page.getByTestId("lift-card").locator("..");
    await card.hover();
    await expect(card).toHaveCSS("transform", "matrix(1, 0, 0, 1, 0, -4)");
  });
});

test.describe("reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  test("cards do not lift and buttons do not press", async ({ page, lang }) => {
    await page.goto(PREVIEW);
    const card = page.getByTestId("lift-card").locator("..");
    await card.hover();
    await expect(card).toHaveCSS("transform", "none");
    const button = page.getByRole("button", { name: COPY[lang].showToast, exact: true });
    await button.hover();
    await page.mouse.down();
    await expect(button).toHaveCSS("transform", "none");
    await page.mouse.up();
  });
});
