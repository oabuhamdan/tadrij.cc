/** Journeys of the panel shell (spec feature 4): panel navbar, side menu per panel, guard states. */
import type { Locator, Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test } from "./fixtures";

type Panel = "student" | "owner" | "admin";

/** The panel shell's copy in each language, from `src/app/strings.{en,ar}.json`. */
const COPY = {
  ar: {
    mainNav: "التنقّل الرئيسي",
    publicNav: ["المسارات", "الدورات", "التدريب المباشر", "تقويمنا", "المدرّبون", "تواصل معنا", "غير متوفر بالعربية"],
    account: "قائمة الحساب",
    langAria: "Switch language to English",
    panels: { student: "لوحة الطالب", owner: "لوحة مالك المسار", admin: "الإدارة العامة" },
    items: {
      student: ["نظرة عامة", "مساري وتقدّمي", "دوراتي", "جلساتي المباشرة", "مساهماتي"],
      owner: ["نظرة عامة", "طلاب المسار", "محرّر المسار", "جلساتي المباشرة", "مراجعة المساهمات"],
      admin: ["الإحصائيات", "المستخدمون والأدوار", "المسارات والمالكون", "الدورات والجلسات", "أقسام الموقع", "إنشاء المسارات بالذكاء الاصطناعي", "المساهمات والبلاغات"],
    },
    viewSite: "عرض الموقع",
    otherPanels: "لوحاتك الأخرى",
    oneNew: "1 جديد",
    signIn: "تسجيل الدخول",
    signInTitle: "سجّل الدخول لتفتح لوحتك",
    noAccessTitle: "ليست لديك هذه اللوحة",
    backHome: "العودة إلى الرئيسية",
    menu: "القائمة",
    notFound: "الصفحة غير موجودة",
  },
  en: {
    mainNav: "Main navigation",
    publicNav: ["Roadmaps", "Courses", "Live Training", "Our Calendar", "Trainers", "Contact Us", "Missing in Arabic"],
    account: "Account menu",
    langAria: "التبديل إلى العربية",
    panels: { student: "Student panel", owner: "Path owner panel", admin: "General admin" },
    items: {
      student: ["Overview", "My path and progress", "My courses", "My live sessions", "My contributions"],
      owner: ["Overview", "Students in my path", "Path editor", "My live sessions", "Review contributions"],
      admin: ["Statistics", "Users and roles", "Paths and owners", "Courses and sessions", "Site sections", "AI path creation", "Contributions and reports"],
    },
    viewSite: "View site",
    otherPanels: "Your other panels",
    oneNew: "1 new",
    signIn: "Sign in",
    signInTitle: "Sign in to open your panel",
    noAccessTitle: "You do not have this panel",
    backHome: "Back to home",
    menu: "Menu",
    notFound: "Page not found",
  },
} as const;

const ITEM_PATHS: Record<Panel, string[]> = {
  student: ["/dashboard", "/my/roadmap", "/my/courses", "/my/live", "/my/contributions"],
  owner: ["/owner", "/owner/students", "/owner/editor", "/owner/live", "/owner/contributions"],
  admin: ["/admin", "/admin/users", "/admin/paths", "/admin/content", "/admin/sections", "/admin/ai-paths", "/admin/contributions"],
};
const PANEL_HOME: Record<Panel, string> = { student: "/dashboard", owner: "/owner", admin: "/admin" };
const PHONE = { width: 390, height: 844 };
const LONG_NAME = "N".repeat(80);

/** Answers `GET /api/viewer` as if this person were signed in (same origin, so no foreign host). */
async function signInAs(page: Page, displayName: string, panels: Panel[]): Promise<void> {
  await page.route("**/api/viewer", (route) =>
    route.fulfill({ json: { viewer: { display_name: displayName, panels } } }),
  );
}

function sideMenu(page: Page, panel: Panel, lang: "ar" | "en"): Locator {
  return page.getByRole("complementary", { name: COPY[lang].panels[panel] });
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test("a student's panel has the panel navbar and the five student items with Overview current", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAs(page, "Nour", ["student"]);
  await page.goto("/design-system/panel/student");

  const banner = page.getByRole("banner");
  // The chip comes first; the breadcrumb repeats the panel name as the current page.
  await expect(banner.getByText(copy.panels.student, { exact: true }).first()).toBeVisible();
  await expect(banner.getByRole("link", { name: copy.viewSite, exact: true })).toHaveAttribute("href", inLanguage("/"));
  await expect(banner.getByRole("button", { name: copy.langAria })).toBeVisible();
  await expect(banner.getByRole("button", { name: copy.account })).toBeVisible();
  await expect(banner.getByRole("navigation", { name: copy.mainNav })).toHaveCount(0);

  const side = sideMenu(page, "student", lang);
  await expect(side.getByText("Nour", { exact: true })).toBeVisible();
  const links = side.getByRole("navigation", { name: copy.panels.student }).getByRole("link");
  await expect(links).toHaveCount(5);
  for (const [index, label] of copy.items.student.entries()) {
    await expect(links.nth(index)).toContainText(label);
    await expect(links.nth(index)).toHaveAttribute("href", inLanguage(ITEM_PATHS.student[index] ?? ""));
  }
  await expect(links.first()).toHaveAttribute("aria-current", "page");
  await expect(side.locator("[aria-current='page']")).toHaveCount(1);

  // Badge: 1 on "My live sessions" is read as "1 new"; 0 on "My courses" draws nothing.
  await expect(links.nth(3)).toHaveAccessibleName(new RegExp(`${copy.items.student[3]}\\s*${copy.oneNew}$`));
  await expect(links.nth(2)).toHaveAccessibleName(copy.items.student[2]);
  await expect(side.getByText(copy.otherPanels)).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
});

test("a path owner sees the owner items, its badges and the student panel among the other panels", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAs(page, "Layla", ["student", "owner"]);
  await page.goto("/design-system/panel/owner");
  const side = sideMenu(page, "owner", lang);
  const links = side.getByRole("navigation", { name: copy.panels.owner }).getByRole("link");
  await expect(links).toHaveText(copy.items.owner.map((label) => new RegExp(`^${label}`)));
  await expect(links.nth(1)).toContainText("3");
  await expect(links.nth(2)).toHaveAccessibleName(copy.items.owner[2]);
  await expect(side.getByText(copy.otherPanels, { exact: true })).toBeVisible();
  await expect(side.getByRole("link", { name: copy.panels.student, exact: true })).toHaveAttribute("href", inLanguage("/dashboard"));
  await expect(side.getByRole("link", { name: copy.panels.admin })).toHaveCount(0);
  await expectNoSeriousA11yViolations(page);
});

test("an admin with every panel sees the admin items and the two other panels", async ({ page, lang }) => {
  const copy = COPY[lang];
  await signInAs(page, "Muna", ["student", "owner", "admin"]);
  await page.goto("/design-system/panel/admin");
  const side = sideMenu(page, "admin", lang);
  const links = side.getByRole("navigation", { name: copy.panels.admin }).getByRole("link");
  await expect(links).toHaveText(copy.items.admin.map((label) => new RegExp(`^${label}`)));
  for (const [index, path] of ITEM_PATHS.admin.entries()) await expect(links.nth(index)).toHaveAttribute("href", inLanguage(path));
  for (const other of ["student", "owner"] as const) {
    await expect(side.getByRole("link", { name: copy.panels[other], exact: true })).toHaveAttribute("href", inLanguage(PANEL_HOME[other]));
  }
  await expect(page.getByRole("banner").getByText(copy.panels.admin, { exact: true }).first()).toBeVisible();
});

test("the side menu sits at the inline start: right in Arabic, left in English", async ({ page, lang }) => {
  await signInAs(page, "Nour", ["student"]);
  await page.goto("/design-system/panel/student");
  const side = await sideMenu(page, "student", lang).boundingBox();
  const main = await page.getByRole("main").boundingBox();
  if (!side || !main) throw new Error("side menu and main must be laid out");
  expect(side.width).toBe(280);
  if (lang === "ar") expect(side.x).toBeGreaterThan(main.x);
  else expect(side.x).toBeLessThan(main.x);
});

test("a 1-character and an 80-character display name fit the side menu", async ({ page, lang }) => {
  await signInAs(page, "R", ["student"]);
  await page.goto("/design-system/panel/student");
  const side = sideMenu(page, "student", lang);
  await expect(side.getByText("R", { exact: true }).first()).toBeVisible();

  await page.unroute("**/api/viewer");
  await signInAs(page, LONG_NAME, ["student"]);
  await page.reload();
  await expect(side.getByText(LONG_NAME)).toBeVisible();
  const box = await side.boundingBox();
  expect(box?.width).toBe(280);
  await expectNoHorizontalScroll(page);
});

test.describe("guard", () => {
  test("a visitor is asked to sign in and sees nothing of the panel", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/design-system/panel/student");
    await expect(page.getByRole("heading", { level: 1, name: copy.signInTitle })).toBeVisible();
    await expect(page.getByRole("main").getByRole("link", { name: copy.signIn, exact: true })).toHaveAttribute(
      "href",
      inLanguage("/sign-in?next=%2Fdesign-system%2Fpanel%2Fstudent"),
    );
    await expect(page.getByRole("complementary")).toHaveCount(0);
    await expect(page.getByRole("link", { name: copy.viewSite })).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
  });

  test("a student opening the admin panel is told it is not theirs and offered their own", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, "Nour", ["student"]);
    await page.goto("/design-system/panel/admin");
    const main = page.getByRole("main");
    await expect(main.getByRole("heading", { level: 1, name: copy.noAccessTitle })).toBeVisible();
    await expect(main.getByRole("link", { name: copy.panels.student, exact: true })).toHaveAttribute("href", inLanguage("/dashboard"));
    await expect(main.getByRole("link", { name: copy.backHome, exact: true })).toHaveAttribute("href", inLanguage("/"));
    await expect(page.getByRole("complementary")).toHaveCount(0);
    await expect(page.getByText(copy.items.admin[1])).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
  });

  test("while the viewer is unknown the panel shows a skeleton, then the panel", async ({ page, lang }) => {
    let answer: () => void = () => undefined;
    const answered = new Promise<void>((resolve) => {
      answer = resolve;
    });
    await page.route("**/api/viewer", async (route) => {
      await answered;
      await route.fulfill({ json: { viewer: { display_name: "Nour", panels: ["student"] } } });
    });
    await page.goto("/design-system/panel/student");
    await expect(page.locator("[aria-busy='true']")).toHaveCount(1);
    await expect(page.getByRole("complementary")).toHaveCount(0);
    answer();
    await expect(sideMenu(page, "student", lang)).toBeVisible();
    await expect(page.locator("[aria-busy='true']")).toHaveCount(0);
  });

  test("an unknown panel shows not found", async ({ page, lang }) => {
    await page.goto("/design-system/panel/teacher");
    await expect(page.getByRole("heading", { level: 1, name: COPY[lang].notFound })).toBeVisible();
  });
});

test.describe("API unavailable", () => {
  // The browser reports the deliberate 503 on the console.
  test.use({ expectedConsoleErrors: [/^Failed to load resource: the server responded with a status of 503/] });

  test("a failed viewer call is treated as a visitor", async ({ page, lang }) => {
    await page.route("**/api/viewer", (route) =>
      route.fulfill({ status: 503, json: { code: "service_unavailable", message: "Unavailable", fields: {} } }),
    );
    await page.goto("/design-system/panel/owner");
    await expect(page.getByRole("heading", { level: 1, name: COPY[lang].signInTitle })).toBeVisible();
    await expect(page.getByRole("complementary")).toHaveCount(0);
  });
});

test.describe("phone", () => {
  test.use({ viewport: PHONE });

  test("the side menu stacks above the content without horizontal scroll", async ({ page, lang }) => {
    await signInAs(page, "Layla", ["student", "owner"]);
    await page.goto("/design-system/panel/owner");
    const side = await sideMenu(page, "owner", lang).boundingBox();
    const main = await page.getByRole("main").boundingBox();
    if (!side || !main) throw new Error("side menu and main must be laid out");
    expect(side.y + side.height).toBeLessThanOrEqual(main.y);
    await expectNoHorizontalScroll(page);
    await expect(page.getByRole("banner").getByText(COPY[lang].panels.owner, { exact: true }).first()).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });

  test("the phone menu lists the panel's items, then the other panels, then the public links", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, "Layla", ["student", "owner"]);
    await page.goto("/design-system/panel/owner");
    await page.getByRole("banner").getByRole("button", { name: copy.menu, exact: true }).click();
    const dialog = page.getByRole("dialog", { name: copy.menu });

    const items = dialog.getByRole("navigation", { name: copy.panels.owner }).getByRole("link");
    await expect(items).toHaveText([...copy.items.owner]);
    await expect(items.first()).toHaveAttribute("aria-current", "page");
    const others = dialog.getByRole("region", { name: copy.otherPanels });
    await expect(others.getByRole("link")).toHaveText([copy.panels.student]);
    await expect(dialog.getByRole("navigation", { name: copy.mainNav }).getByRole("link")).toHaveText([...copy.publicNav]);

    // Order on screen: panel items, other panels, public links.
    const [itemsBox, othersBox, publicBox] = await Promise.all([
      items.first().boundingBox(),
      others.boundingBox(),
      dialog.getByRole("navigation", { name: copy.mainNav }).boundingBox(),
    ]);
    if (!itemsBox || !othersBox || !publicBox) throw new Error("menu parts must be laid out");
    expect(itemsBox.y).toBeLessThan(othersBox.y);
    expect(othersBox.y).toBeLessThan(publicBox.y);
    await expectNoSeriousA11yViolations(page);

    // The click opens the real owner page, which asks for the owner's paths; the faked viewer has no
    // session, so answer that call too instead of letting the API refuse it (401 in the console).
    await page.route("**/api/owner/paths?*", (route) =>
      route.fulfill({ json: { items: [], limit: 50, offset: 0, total: 0 } }),
    );
    await items.nth(1).click();
    await expect(dialog).toBeHidden();
    await expect(page).toHaveURL(inLanguage("/owner/students"));
  });
});
