/**
 * Journeys of feature depth-maps in English and Arabic: the visitor's map re-lays out when the
 * depth changes, and the owner sets "Appears from" and gives a topic its own place at a depth.
 * Each run makes its own live path through the API (as the seeded admin, who may edit any path)
 * and sets it back to a draft afterwards, so the seeded sample paths are untouched.
 */
import type { Page } from "@playwright/test";
import { expect, test, type Language } from "./fixtures";

const COPY = {
  ar: {
    depths: { 1: "الأساسيات", 2: "التمكّن", 3: "الإتقان" },
    appearsFrom: "يظهر من",
    mapAt: "الخريطة عند",
    reset: /أعد .* إلى مكانه الأساسي/,
  },
  en: {
    depths: { 1: "Essentials", 2: "Practitioner", 3: "Mastery" },
    appearsFrom: "Appears from",
    mapAt: "Map shown at",
    reset: /Reset .* to base position/,
  },
} as const;

const PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

interface MadePath {
  slug: string;
  first: string;
  second: string;
  third: string;
}

let madeSlug: string | null = null;

async function csrf(page: Page): Promise<Record<string, string>> {
  const { token } = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  return { "X-CSRF-Token": token };
}

async function signInAsAdmin(page: Page): Promise<void> {
  const response = await page.request.post("/api/auth/sign-in", {
    headers: await csrf(page),
    data: { email: "muna@tadrij.example", password: PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** A live path of its own: three topics in a row, the middle one appearing only from Practitioner. */
async function makeLivePath(page: Page, lang: Language): Promise<MadePath> {
  await signInAsAdmin(page);
  const write = async (method: "post" | "patch", url: string, data: object) => {
    const response = await page.request[method](url, { headers: await csrf(page), data });
    expect(response.ok(), `${method} ${url}`).toBe(true);
    return (await response.json()) as { slug: string };
  };
  const title = `E2E depth map ${lang}`;
  const created = await write("post", "/api/admin/paths", {
    title: { ar: `خريطة العمق ${lang}`, en: title },
    summary: { ar: "مسار اختبار", en: "A test path" },
    field: "software",
  });
  madeSlug = created.slug;
  const topics = `/api/owner/paths/${created.slug}/topics`;
  const names = ["Alpha", "Beta", "Gamma"] as const;
  const slugs: string[] = [];
  for (const [index, name] of names.entries()) {
    const made = await write("post", topics, {
      kind: "topic",
      title: { ar: `${name} ع`, en: `${name} ${lang}` },
      comes_after: index === 0 ? null : slugs[index - 1],
    });
    slugs.push(made.slug);
  }
  const [first, second, third] = slugs as [string, string, string];
  await write("patch", `${topics}/${second}`, { from_depth: 2 });
  await write("patch", `/api/admin/paths/${created.slug}`, {
    owner: "khaled-nasser",
    audience: "beginner",
    hours: { essentials: 10, practitioner: 20, mastery: 30 },
    reviewed_on: "2026-01-05",
    status: "live",
  });
  return { slug: created.slug, first, second, third };
}

test.afterEach(async ({ page }) => {
  if (!madeSlug) return;
  const slug = madeSlug;
  madeSlug = null;
  await page.request.patch(`/api/admin/paths/${slug}`, {
    headers: await csrf(page),
    data: { status: "draft" },
  });
});

const nodeButton = (page: Page, slug: string) => page.locator(`button[data-node="${slug}"]`);

test("the map changes when the depth changes: a topic appears and the trail follows", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const path = await makeLivePath(page, lang);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`/roadmaps/${path.slug}`);
  const switcher = page.getByRole("radiogroup").first();

  // Essentials: the middle topic is not on the map and the list.
  await expect(nodeButton(page, path.first)).toBeVisible();
  await expect(nodeButton(page, path.third)).toBeVisible();
  await expect(nodeButton(page, path.second)).toHaveCount(0);

  // Practitioner: it appears.
  await switcher.getByRole("radio", { name: copy.depths[2] }).click();
  await expect(page).toHaveURL(/depth=practitioner/);
  await expect(nodeButton(page, path.second)).toBeVisible();

  // Back to Essentials: gone again and the map has two nodes.
  await switcher.getByRole("radio", { name: copy.depths[1] }).click();
  await expect(nodeButton(page, path.second)).toHaveCount(0);
  await expect(page.locator("button[data-node]")).toHaveCount(2);
});

test("a topic with its own place at a depth moves when that depth is chosen", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const path = await makeLivePath(page, lang);
  // At Mastery every topic has its own place, so that depth is a complete layout.
  for (const [slug, x] of [[path.first, 100], [path.second, 300], [path.third, 640]] as const) {
    const place = await page.request.put(`/api/owner/paths/${path.slug}/topics/${slug}/positions/3`, {
      headers: await csrf(page),
      data: { map_x: x, map_y: 120 },
    });
    expect(place.ok()).toBe(true);
  }
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`/roadmaps/${path.slug}`);
  const centre = async () =>
    page.locator(`button[data-node="${path.third}"]`).locator("xpath=..").getAttribute("data-cx");
  await expect(nodeButton(page, path.third)).toBeVisible();
  const atEssentials = await centre();
  await page.getByRole("radiogroup").first().getByRole("radio", { name: copy.depths[3] }).click();
  await expect.poll(centre).not.toBe(atEssentials);
});

test("the owner sets Appears from and moves a topic at one depth, then resets it", async ({
  page,
  lang,
}) => {
  const copy = COPY[lang];
  const path = await makeLivePath(page, lang);
  const editor = async () =>
    (await (await page.request.get(`/api/owner/paths/${path.slug}/editor`)).json()) as {
      topics: {
        slug: string;
        kind: string;
        from_depth: number;
        positions: { depth: number }[];
      }[];
    };
  const node = async (slug: string) => (await editor()).topics.find((item) => item.slug === slug);

  await page.goto(`/owner/editor?path=${path.slug}&topic=${path.third}`);
  await expect(page.getByRole("combobox", { name: copy.appearsFrom })).toHaveValue("1");

  // Appears from Mastery: saved, and a visitor at Practitioner no longer sees the topic.
  await page
    .getByRole("combobox", { name: copy.appearsFrom })
    .selectOption({ label: copy.depths[3] });
  await expect.poll(async () => (await node(path.third))?.from_depth).toBe(3);
  await page.goto(`/roadmaps/${path.slug}?depth=practitioner`);
  await expect(nodeButton(page, path.second)).toBeVisible();
  await expect(nodeButton(page, path.third)).toHaveCount(0);

  // At Mastery, an arrow key moves the focused topic: it gets its own place at that depth.
  await page.goto(`/owner/editor?path=${path.slug}&topic=${path.third}`);
  const group = page.getByRole("group", { name: copy.mapAt });
  await group.getByRole("radio", { name: copy.depths[3] }).check();
  const moved = nodeButton(page, path.third);
  await moved.focus();
  await page.keyboard.press("ArrowDown");
  await expect
    .poll(async () => (await node(path.third))?.positions.map((place) => place.depth))
    .toEqual([3]);

  // Reset to base position removes only that override.
  await page.getByRole("button", { name: copy.reset }).click();
  await expect.poll(async () => (await node(path.third))?.positions).toEqual([]);
});
