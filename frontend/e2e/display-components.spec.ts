/** Journeys of the display components on the preview page (spec feature 2), in Arabic and English. */
import { expect, expectNoSeriousA11yViolations, test, type Language } from "./fixtures";

const PREVIEW = "/design-system";
const BROKEN_PHOTO = "https://picsum.photos/id/0/broken.jpg";

const COPY = {
  ar: {
    portrait: (name: string) => `صورة توضيحية: ${name}`,
    layla: "ليلى حدّاد",
    omar: "عمر الخطيب",
    sara: "سارة منصور",
    khaled: "خالد ناصر",
    initialName: "رنا",
    initial: "ر",
    stack: "5 متعلّمين في هذا المسار",
    covers: ["رسم: نافذة متصفّح", "رسم: شعار JavaScript", "رسم: فروع Git", "رسم: ذرّة React", "رسم: خوادم", "رسم: جدول بيانات", "رسم: رسم بياني في Python", "رسم: لوحة مؤشرات", "رسم: هاتف", "رسم: صاروخ إطلاق"],
    coverPhoto: "حاسوب محمول على مكتب",
    depth: "العمق",
    essentials: "الأساسيات",
    practitioner: "التمكّن",
    mastery: "الإتقان",
    chosenMastery: "العمق المختار: الإتقان",
    forward: "ArrowLeft",
  },
  en: {
    portrait: (name: string) => `Illustrated portrait: ${name}`,
    layla: "Layla Haddad",
    omar: "Omar Al-Khatib",
    sara: "Sara Mansour",
    khaled: "Khaled Nasser",
    initialName: "Rana",
    initial: "R",
    stack: "5 learners on this path",
    covers: [
      "Illustration: browser window",
      "Illustration: JavaScript logo",
      "Illustration: Git branches",
      "Illustration: React atom",
      "Illustration: servers",
      "Illustration: data table",
      "Illustration: a chart in Python",
      "Illustration: dashboard",
      "Illustration: phone",
      "Illustration: launch rocket",
    ],
    coverPhoto: "A laptop on a desk",
    depth: "Depth",
    essentials: "Essentials",
    practitioner: "Practitioner",
    mastery: "Mastery",
    chosenMastery: "Chosen depth: Mastery",
    forward: "ArrowRight",
  },
} as const satisfies Record<Language, unknown>;

test("portraits, photos and covers carry their labels and fall back without a broken image", async ({ page, lang }) => {
  // The media host answers this one photo with something that is not an image: it fails to load.
  await page.route(BROKEN_PHOTO, (route) => route.fulfill({ status: 200, contentType: "text/plain", body: "not an image" }));
  await page.goto(PREVIEW);
  const copy = COPY[lang];
  const portraits = page.getByRole("region", { name: lang === "ar" ? "صور توضيحية" : "Illustrated portraits" });
  await expect(portraits.getByRole("img")).toHaveCount(12);
  await expect(portraits.getByRole("img", { name: copy.portrait(copy.layla) })).toBeVisible();

  const photos = page.getByRole("region", { name: lang === "ar" ? "الصور والبدائل" : "Photos and fallbacks" });
  await photos.scrollIntoViewIfNeeded(); // the photos load lazily, near the viewport
  const photo = photos.getByRole("img", { name: copy.omar, exact: true });
  await expect(photo).toHaveAttribute("src", /^https:\/\//);
  await expect(photo).toHaveAttribute("loading", "lazy");
  await expect(photos.getByRole("img", { name: copy.portrait(copy.sara) })).toBeVisible();
  await expect(photos.getByRole("img", { name: copy.sara, exact: true })).toHaveCount(0);
  await expect(photos.getByRole("img", { name: copy.portrait(copy.khaled) })).toBeVisible();
  await expect(page.locator("img[src^='http:']")).toHaveCount(0);
  await expect(photos.getByRole("img", { name: copy.initialName, exact: true })).toHaveText(copy.initial);
  await expect(photos.getByText(copy.stack)).toBeVisible();

  for (const label of copy.covers) await expect(page.getByRole("img", { name: label }).first()).toBeVisible();
  const cover = page.getByRole("img", { name: copy.coverPhoto });
  await cover.scrollIntoViewIfNeeded();
  await expect(cover).toHaveAttribute("src", /^https:\/\//);
  await expect(cover).toHaveCSS("object-fit", "cover");
  await expect(page.getByRole("img", { name: copy.covers[0] }).first()).toHaveCSS("transform", "none");

  await expectNoSeriousA11yViolations(page);
});

test("the depth switch picks Mastery with the arrow keys in the reading direction", async ({ page, lang }) => {
  await page.goto(PREVIEW);
  const copy = COPY[lang];
  const group = page.getByRole("radiogroup", { name: copy.depth });
  const practitioner = group.getByRole("radio", { name: copy.practitioner });
  const mastery = group.getByRole("radio", { name: copy.mastery });
  const essentials = group.getByRole("radio", { name: copy.essentials });
  await expect(practitioner).toHaveAttribute("aria-checked", "true");
  await expect(group.getByRole("radio")).toHaveCount(3);

  // Tab reaches the checked radio only (roving tabindex).
  await expect(practitioner).toHaveAttribute("tabindex", "0");
  await expect(mastery).toHaveAttribute("tabindex", "-1");
  await expect(essentials).toHaveAttribute("tabindex", "-1");
  await practitioner.focus();

  await page.keyboard.press(copy.forward);
  await expect(mastery).toBeFocused();
  await expect(mastery).toHaveAttribute("aria-checked", "true");
  await expect(practitioner).toHaveAttribute("aria-checked", "false");
  await expect(page.getByTestId("depth-chosen")).toHaveText(copy.chosenMastery);

  await page.keyboard.press("Home");
  await expect(essentials).toHaveAttribute("aria-checked", "true");
  await page.keyboard.press("ArrowUp");
  await expect(mastery).toHaveAttribute("aria-checked", "true");
  await essentials.click();
  await expect(essentials).toHaveAttribute("aria-checked", "true");

  // Two presses in the same tick step twice: each one starts from the radio that has focus.
  await essentials.focus();
  await essentials.evaluate((element) => {
    for (let press = 0; press < 2; press += 1) {
      (document.activeElement ?? element).dispatchEvent(
        new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true, cancelable: true }),
      );
    }
  });
  await expect(mastery).toBeFocused();
  await expect(mastery).toHaveAttribute("aria-checked", "true");
  await essentials.click();

  // At phone width every radio still holds its stripes and its label, checked (bold) or not.
  await page.setViewportSize({ width: 390, height: 900 });
  const radios = await group.getByRole("radio").all();
  for (const chosen of radios) {
    await chosen.click();
    for (const radio of radios) {
      const fits = await radio.evaluate((element) => element.scrollWidth <= element.clientWidth);
      expect(fits).toBe(true);
    }
  }
});

test("a stat tile counts up and ends at its final value, which is all a screen reader hears", async ({ page }) => {
  await page.goto(PREVIEW);
  const tile = page.getByRole("region", { name: /Stat tiles|بطاقات الأرقام/ });
  await expect(tile.getByTestId("stat-animated").first()).toHaveText("4,812");
  await expect(tile.getByTestId("stat-animated").first()).toHaveAttribute("aria-hidden", "true");
  await expect(tile.locator(".visually-hidden").first()).toHaveText("4,812");
});

test.describe("reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  test("a stat tile shows its final value at once", async ({ page }) => {
    await page.goto(PREVIEW);
    const value = page.getByTestId("stat-animated").first();
    await value.waitFor();
    expect(await value.textContent()).toBe("4,812");
  });
});
