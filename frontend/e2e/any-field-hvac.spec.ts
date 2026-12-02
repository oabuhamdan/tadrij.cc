/** Journey of the non-tech sample path (any-field feature generic-copy): HVAC, from its card to its map. */
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

const COPY = {
  ar: {
    hvac: "أنظمة التكييف والتبريد",
    open: "افتح الخريطة",
    field: "الهندسة الميكانيكية",
    filterLabel: "المجال",
    topics: "4 مواضيع",
    firstTopic: "أساسيات الحرارة",
  },
  en: {
    hvac: "HVAC Systems",
    open: "Open the map",
    field: "Mechanical engineering",
    filterLabel: "Field",
    topics: "4 topics",
    firstTopic: "Heat basics",
  },
} as const;

test("a visitor finds the HVAC path under its field and reads its map", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  await page.goto("/roadmaps");
  await page
    .getByRole("group", { name: copy.filterLabel })
    .getByRole("button", { name: copy.field, exact: true })
    .click();
  await expect(page).toHaveURL(/field=mechanical-engineering/);
  await expect(page.getByRole("article")).toHaveCount(1);
  const card = page.getByRole("article").filter({
    has: page.getByRole("heading", { level: 2, name: copy.hvac, exact: true }),
  });
  await card
    .getByRole("link", { name: new RegExp(`${copy.open}.*${copy.hvac}`) })
    .click();
  await expect(page).toHaveURL(inLanguage("/roadmaps/hvac-basics"));
  await expect(page.getByRole("heading", { level: 1 })).toContainText(copy.hvac);
  await expect(page.getByText(copy.topics).first()).toBeVisible();
  await expect(page.getByText(copy.firstTopic).first()).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("on a phone an HVAC topic opens its topic sheet", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/roadmaps/hvac-basics");
  await page.getByRole("button", { name: new RegExp(copy.firstTopic) }).first().click();
  await expect(page.getByRole("dialog", { name: copy.firstTopic })).toBeVisible();
});
