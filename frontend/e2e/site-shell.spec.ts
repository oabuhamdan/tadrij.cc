/** Journeys of the public site shell (spec feature 3): navbar, back bar, footer, phone menu. */
import type { Locator, Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, inLanguage, test, type Language } from "./fixtures";

type Panel = "student" | "owner" | "admin";

/** The shell's copy in each language, from `src/app/strings.{en,ar}.json`. */
const COPY = {
  ar: {
    home: "مسار، الصفحة الرئيسية",
    mainNav: "التنقّل الرئيسي",
    nav: ["المسارات", "الدورات", "التدريب المباشر", "تقويمنا", "المدرّبون", "تواصل معنا", "غير متوفر بالعربية"],
    otherLang: "English",
    langAria: "Switch language to English",
    signIn: "تسجيل الدخول",
    signUp: "أنشئ حساباً",
    signOut: "تسجيل الخروج",
    myPanel: "لوحتي",
    account: "قائمة الحساب",
    yourPanels: "لوحاتك",
    panels: { student: "لوحة الطالب", owner: "لوحة مالك المسار", admin: "الإدارة العامة" },
    back: "رجوع",
    crumbs: "مسار التنقّل",
    homeCrumb: "الرئيسية",
    notFound: "الصفحة غير موجودة",
    liveHeading: "تعلّم مع المدرّب، مباشرة",
    learn: "تعلّم",
    about: "مسار",
    copyright: "© 2026 مسار",
    sponsors: "الرعاة",
    missingArabic: "غير متوفر بالعربية",
    legal: ["سياسة الخصوصية", "شروط الاستخدام"],
    menu: "القائمة",
    close: "إغلاق",
    panelCount: { 1: "لديك لوحة واحدة", 3: "لديك 3 لوحات" },
    studentHint: "تقدّمي ودوراتي",
    errorTitle: "حدث خطأ ما",
    errorBody: "يرجى إعادة تحميل الصفحة.",
    reload: "إعادة التحميل",
  },
  en: {
    home: "Tadrij home",
    mainNav: "Main navigation",
    nav: ["Roadmaps", "Courses", "Live Training", "Our Calendar", "Trainers", "Contact Us", "Missing in Arabic"],
    otherLang: "العربية",
    langAria: "التبديل إلى العربية",
    signIn: "Sign in",
    signUp: "Sign up",
    signOut: "Sign out",
    myPanel: "My panel",
    account: "Account menu",
    yourPanels: "Your panels",
    panels: { student: "Student panel", owner: "Path owner panel", admin: "General admin" },
    back: "Back",
    crumbs: "Breadcrumb",
    homeCrumb: "Home",
    notFound: "Page not found",
    liveHeading: "Learn with the trainer, live",
    learn: "Learn",
    about: "Tadrij",
    copyright: "© 2026 Tadrij",
    sponsors: "Sponsors",
    missingArabic: "Missing in Arabic",
    legal: ["Privacy Policy", "Terms of Use"],
    menu: "Menu",
    close: "Close",
    panelCount: { 1: "You have 1 panel", 3: "You have 3 panels" },
    studentHint: "My progress and courses",
    errorTitle: "Something went wrong",
    errorBody: "Please reload the page.",
    reload: "Reload",
  },
} as const;

/** The crash route's thrown message (`design-preview:crash.message`), never shown on the page. */
const CRASH: Record<Language, string> = { ar: "مسار تعطّل تجريبي في معاينة التصميم", en: "Design preview crash route" };
const NAV_PATHS = ["/roadmaps", "/courses", "/live", "/calendar", "/trainers", "/contact", "/missing-arabic"];
const PANEL_PATHS: Record<Panel, string> = { student: "/dashboard", owner: "/owner", admin: "/admin" };
const PHONE = { width: 390, height: 844 };
const MIRRORED = "matrix(-1, 0, 0, 1, 0, 0)";

const QUIET_KPI = { value: 0, change: null, change_is_percent: false, series: [0, 0] };
const EMPTY_OVERVIEW = {
  days: 30,
  today: "2026-11-26",
  daily: [],
  paths: [],
  attention: { courses_in_review: 0 },
  people: { students: 0, trainers: 0, owners: 0, admins: 0 },
  kpis: { accounts: QUIET_KPI, joined: QUIET_KPI, courses_tracked: QUIET_KPI, lessons_finished: QUIET_KPI },
};

/** Answers `GET /api/viewer` as if this person were signed in (same origin, so no foreign host). */
async function signInAs(page: Page, displayName: string, panels: Panel[]): Promise<void> {
  await page.route("**/api/viewer", (route) =>
    route.fulfill({ json: { viewer: { display_name: displayName, panels } } }),
  );
}

function banner(page: Page): Locator {
  return page.getByRole("banner");
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow, "no horizontal scroll").toBeLessThanOrEqual(0);
}

test("a visitor's navbar has the logo, six sections, the language button and the sign-in links", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/");
  await expect(banner(page).getByRole("link", { name: copy.home, exact: true })).toHaveAttribute("href", inLanguage("/"));
  const nav = banner(page).getByRole("navigation", { name: copy.mainNav });
  const links = nav.getByRole("link");
  await expect(links).toHaveText([...copy.nav]);
  for (const [index, path] of NAV_PATHS.entries()) await expect(links.nth(index)).toHaveAttribute("href", inLanguage(path));
  await expect(nav.locator("[aria-current]")).toHaveCount(0);

  const language = banner(page).getByRole("button", { name: copy.langAria, exact: true });
  await expect(language).toHaveText(copy.otherLang);
  await expect(banner(page).getByRole("link", { name: copy.signIn, exact: true })).toHaveAttribute("href", inLanguage("/sign-in"));
  await expect(banner(page).getByRole("link", { name: copy.signUp, exact: true })).toHaveAttribute("href", inLanguage("/sign-up"));
  await expect(banner(page).getByRole("button", { name: copy.account })).toHaveCount(0);

  // Home has no back bar (design note n_comp).
  await expect(page.getByRole("navigation", { name: copy.crumbs })).toHaveCount(0);
  await expect(page.getByRole("main")).toHaveAttribute("id", "main");
  await expect(page.getByRole("contentinfo")).toBeVisible();
  // Home's entrance fades must have ended, or axe measures a half-faded card.
  await page.evaluate(() =>
    Promise.all(
      document
        .getAnimations()
        .filter((animation) => animation.effect?.getTiming().iterations !== Infinity)
        .map((animation) => animation.finished),
    ),
  );
  await expectNoSeriousA11yViolations(page);
});

test("the current section is underlined and announced as the current page", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/design-system/site/live");
  const nav = banner(page).getByRole("navigation", { name: copy.mainNav });
  const current = nav.locator("[aria-current='page']");
  await expect(current).toHaveCount(1);
  await expect(current).toHaveText(copy.nav[2]);
  await expect(current).toHaveCSS("border-bottom-style", "solid");
  await expect(nav.getByRole("link", { name: copy.nav[0] })).toHaveCSS("border-bottom-color", "rgba(0, 0, 0, 0)");
  await expect(page).toHaveTitle(lang === "ar" ? "التدريب المباشر · تدريج" : "Live Training · Tadrij");
});

test("not found has the back bar and breadcrumb; Back returns home", async ({ page, lang }) => {
  const copy = COPY[lang];
  await page.goto("/no-such-page");
  const crumbs = page.getByRole("navigation", { name: copy.crumbs });
  await expect(crumbs.getByRole("link", { name: copy.homeCrumb, exact: true })).toHaveAttribute("href", inLanguage("/"));
  await expect(crumbs.locator("[aria-current='page']")).toHaveText(copy.notFound);
  await expect(page).toHaveTitle(lang === "ar" ? "الصفحة غير موجودة · تدريج" : "Page not found · Tadrij");
  await expectNoSeriousA11yViolations(page);
  await banner(page).getByRole("link", { name: copy.back, exact: true }).click();
  await expect(page).toHaveURL(inLanguage("/"));
  await expect(page.getByRole("navigation", { name: copy.crumbs })).toHaveCount(0);
});

test("the language button mirrors the back chevron and the choice survives a reload", async ({ page, lang }) => {
  const other: Language = lang === "ar" ? "en" : "ar";
  await page.goto("/no-such-page");
  const chevron = banner(page).getByRole("link", { name: COPY[lang].back, exact: true }).locator("svg");
  // design: the back chevron points right in Arabic (drawn so) and left in English (mirrored).
  await expect(chevron).toHaveCSS("transform", lang === "ar" ? "none" : MIRRORED);
  await banner(page).getByRole("button", { name: COPY[lang].langAria }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", other === "ar" ? "rtl" : "ltr");
  const back = banner(page).getByRole("link", { name: COPY[other].back, exact: true }).locator("svg");
  await expect(back).toHaveCSS("transform", other === "ar" ? "none" : MIRRORED);
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", other);
  await expect(banner(page).getByRole("button", { name: COPY[other].langAria })).toHaveText(COPY[other].otherLang);
});

test("the footer has the link groups, the configured email and the year from the app clock", async ({ page, lang, request }) => {
  const copy = COPY[lang];
  const site = (await (await request.get("/api/site")).json()) as { contact_email: string };
  await page.goto("/");
  const footer = page.getByRole("contentinfo");
  await expect(footer.getByRole("navigation", { name: copy.learn }).getByRole("link")).toHaveText([...copy.nav.slice(0, 4)]);
  const about = footer.getByRole("navigation", { name: copy.about, exact: true }).getByRole("link");
  await expect(about).toHaveText([copy.nav[4], copy.nav[5], copy.sponsors, copy.missingArabic, ...copy.legal, copy.signIn]);
  const email = footer.getByRole("link", { name: site.contact_email });
  await expect(email).toHaveAttribute("href", `mailto:${site.contact_email}`);
  await expect(footer.getByRole("button", { name: copy.langAria })).toHaveText(copy.otherLang);
  await expect(footer).toContainText(copy.copyright);
  await expect(footer).toHaveCSS("direction", lang === "ar" ? "rtl" : "ltr");
});

test("while the viewer is unknown the account area stays blank, then shows the visitor links", async ({ page, lang }) => {
  let release: () => void = () => undefined;
  const answered = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/viewer", async (route) => {
    await answered;
    await route.continue();
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(banner(page).getByRole("link", { name: COPY[lang].signIn })).toHaveCount(0);
  await expect(banner(page).getByRole("button", { name: COPY[lang].account })).toHaveCount(0);
  release();
  await expect(banner(page).getByRole("link", { name: COPY[lang].signIn, exact: true })).toBeVisible();
});

test.describe("API unavailable", () => {
  // The browser reports each deliberate 503 on the console.
  test.use({ expectedConsoleErrors: [/^Failed to load resource: the server responded with a status of 503/] });

  test("a failed viewer call shows visitor mode, never an error", async ({ page, lang }) => {
    await page.route("**/api/viewer", (route) =>
      route.fulfill({ status: 503, json: { code: "service_unavailable", message: "Unavailable", fields: {} } }),
    );
    await page.goto("/");
    await expect(banner(page).getByRole("link", { name: COPY[lang].signUp, exact: true })).toBeVisible();
    await expect(page.getByRole("alert")).toHaveCount(0);
  });

  test("the footer omits the email line when the site info cannot be loaded", async ({ page }) => {
    await page.route("**/api/site", (route) =>
      route.fulfill({ status: 503, json: { code: "service_unavailable", message: "Unavailable", fields: {} } }),
    );
    await page.goto("/");
    const footer = page.getByRole("contentinfo");
    // The brand comes from the same call, so the neutral fallback stands in for it.
    await expect(footer).toContainText("© 2026 …");
    await expect(footer.locator("a[href^='mailto:']")).toHaveCount(0);
  });
});

test.describe("signed in", () => {
  test("a student sees My panel and an avatar menu with only the student panel", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, lang === "ar" ? "نور سليمان" : "nour Suleiman", ["student"]);
    await page.goto("/");
    await expect(banner(page).getByRole("link", { name: copy.myPanel })).toHaveAttribute("href", inLanguage("/dashboard"));
    await expect(banner(page).getByRole("link", { name: copy.signIn })).toHaveCount(0);
    const avatar = banner(page).getByRole("button", { name: copy.account });
    await expect(avatar).toHaveAttribute("aria-haspopup", "menu");
    await expect(avatar).toHaveAttribute("aria-expanded", "false");
    await expect(avatar).toHaveText(lang === "ar" ? "ن" : "N");
    await expect(page.getByRole("contentinfo").getByRole("link", { name: copy.myPanel })).toBeVisible();

    await avatar.click();
    await expect(avatar).toHaveAttribute("aria-expanded", "true");
    const menu = page.getByRole("menu", { name: copy.yourPanels });
    await expect(menu.getByRole("menuitem")).toHaveText([copy.panels.student, copy.signOut]);
    await expect(menu.getByRole("menuitem").first()).toBeFocused();
    // Home's entrance fades must have ended, or axe measures a half-faded card.
    await page.evaluate(() =>
      Promise.all(
        document
          .getAnimations()
          .filter((animation) => animation.effect?.getTiming().iterations !== Infinity)
          .map((animation) => animation.finished),
      ),
    );
    await expectNoSeriousA11yViolations(page);
    await page.keyboard.press("Escape");
    await expect(menu).toHaveCount(0);
    await expect(avatar).toBeFocused();
    await expect(avatar).toHaveAttribute("aria-expanded", "false");
  });

  test("a person with all three panels moves through them with the arrow keys and picks one", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, "Layla", ["student", "owner", "admin"]);
    await page.goto("/");
    await banner(page).getByRole("button", { name: copy.account }).click();
    const items = page.getByRole("menu").getByRole("menuitem");
    await expect(items).toHaveText([copy.panels.student, copy.panels.owner, copy.panels.admin, copy.signOut]);
    for (const [index, panel] of (["student", "owner", "admin"] as const).entries()) {
      await expect(items.nth(index)).toHaveAttribute("href", inLanguage(PANEL_PATHS[panel]));
    }
    await page.keyboard.press("ArrowDown");
    await expect(items.nth(1)).toBeFocused();
    await page.keyboard.press("ArrowDown");
    await page.keyboard.press("ArrowDown");
    await expect(items.nth(3)).toBeFocused();
    await page.keyboard.press("ArrowDown");
    await expect(items.nth(0)).toBeFocused();
    await page.keyboard.press("ArrowUp");
    await expect(items.nth(3)).toBeFocused();
    await page.keyboard.press("ArrowUp");
    await expect(items.nth(2)).toBeFocused();
    // The stubbed viewer has no session, so the admin page it lands on gets an empty overview instead of a 401.
    await page.route("**/api/admin/overview*", (route) => route.fulfill({ json: EMPTY_OVERVIEW }));
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(inLanguage("/admin"));
    await expect(page.getByRole("menu")).toHaveCount(0);
  });

  test("a path owner sees two panels and a click outside closes the menu", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, "Omar", ["student", "owner"]);
    await page.goto("/");
    await banner(page).getByRole("button", { name: copy.account }).click();
    await expect(page.getByRole("menu").getByRole("menuitem")).toHaveText([copy.panels.student, copy.panels.owner, copy.signOut]);
    await page.getByRole("heading", { level: 1 }).click();
    await expect(page.getByRole("menu")).toHaveCount(0);
  });

  test("an 80-character display name does not break the navbar", async ({ page, lang }) => {
    await signInAs(page, "W".repeat(80), ["student"]);
    await page.goto("/");
    await expect(banner(page).getByRole("button", { name: COPY[lang].account })).toHaveText("W");
    await expectNoHorizontalScroll(page);
  });
});

test.describe("phone", () => {
  test.use({ viewport: PHONE });

  test("the Menu button opens the full-screen menu, which traps focus and closes with Escape", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/");
    await expect(banner(page).getByRole("navigation", { name: copy.mainNav })).toBeHidden();
    await expect(banner(page).getByRole("button", { name: copy.langAria })).toBeHidden();
    await expectNoHorizontalScroll(page);
    const open = banner(page).getByRole("button", { name: copy.menu, exact: true });
    await expect(open).toHaveAttribute("aria-expanded", "false");
    await open.click();
    await expect(open).toHaveAttribute("aria-expanded", "true");

    const dialog = page.getByRole("dialog", { name: copy.menu });
    await expect(dialog).toBeVisible();
    await expect(dialog.getByRole("button", { name: copy.close })).toBeFocused();
    await expect(dialog.getByRole("link", { name: copy.signUp })).toHaveAttribute("href", inLanguage("/sign-up"));
    await expect(dialog.getByRole("link", { name: copy.signIn })).toHaveAttribute("href", inLanguage("/sign-in"));
    const links = dialog.getByRole("navigation", { name: copy.mainNav }).getByRole("link");
    await expect(links).toHaveText([...copy.nav]);
    await expect(links.first()).toHaveCSS("min-height", "56px");
    await expect(links.first().locator("svg")).toHaveCSS("transform", lang === "ar" ? "none" : MIRRORED);
    await expect(dialog.getByRole("button", { name: copy.langAria })).toHaveText(copy.otherLang);
    await expectNoSeriousA11yViolations(page);

    for (let step = 0; step < 14; step += 1) {
      await page.keyboard.press("Tab");
      expect(await dialog.evaluate((node) => node.contains(document.activeElement)), "focus stays in the menu").toBe(true);
    }
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(open).toBeFocused();
    await expect(open).toHaveAttribute("aria-expanded", "false");
  });

  test("choosing a section navigates and closes the menu", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/");
    await banner(page).getByRole("button", { name: copy.menu, exact: true }).click();
    const dialog = page.getByRole("dialog", { name: copy.menu });
    await dialog.getByRole("link", { name: copy.nav[2] }).click();
    await expect(page).toHaveURL(inLanguage("/live"));
    await expect(dialog).toBeHidden();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.liveHeading);
  });

  test("a signed-in person with one panel sees a card with the singular count and the student hint", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, "ل", ["student"]);
    await page.goto("/");
    await banner(page).getByRole("button", { name: copy.menu, exact: true }).click();
    const dialog = page.getByRole("dialog", { name: copy.menu });
    await expect(dialog).toContainText(copy.panelCount[1]);
    const panel = dialog.getByRole("link", { name: new RegExp(copy.panels.student) });
    await expect(panel).toHaveAttribute("href", inLanguage("/dashboard"));
    await expect(panel).toContainText(copy.studentHint);
    await expect(dialog.getByRole("link", { name: copy.signIn })).toHaveCount(0);
    await expectNoHorizontalScroll(page);
  });

  test("an admin with three panels and an 80-character name sees every panel without overflow", async ({ page, lang }) => {
    const copy = COPY[lang];
    await signInAs(page, "م".repeat(80), ["student", "owner", "admin"]);
    await page.goto("/");
    await banner(page).getByRole("button", { name: copy.menu, exact: true }).click();
    const dialog = page.getByRole("dialog", { name: copy.menu });
    await expect(dialog).toContainText(copy.panelCount[3]);
    for (const panel of ["student", "owner", "admin"] as const) {
      await expect(dialog.getByRole("link", { name: new RegExp(copy.panels[panel]) })).toHaveAttribute("href", inLanguage(PANEL_PATHS[panel]));
    }
    const overflow = await dialog.evaluate((node) => node.scrollWidth - node.clientWidth);
    expect(overflow, "no horizontal scroll in the menu").toBeLessThanOrEqual(0);
    await expectNoSeriousA11yViolations(page);
  });
});

test.describe("router error page", () => {
  // The crash route throws on purpose (its message from the design-preview strings); React
  // Router and React report the caught error on the console. Only those reports are tolerated.
  test.use({
    expectedConsoleErrors: [new RegExp(`^(React Router caught the following error during render )?Error: (${CRASH.ar}|${CRASH.en})\n`)],
  });

  test("a crash shows the localized message without details, and Reload reloads", async ({ page, lang }) => {
    const copy = COPY[lang];
    await page.goto("/design-system/crash");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.errorTitle);
    await expect(page.getByRole("main")).toContainText(copy.errorBody);
    await expect(page.getByText(CRASH[lang])).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
    const reloaded = page.waitForEvent("load");
    await page.getByRole("button", { name: copy.reload }).click();
    await reloaded;
    await expect(page).toHaveURL(inLanguage("/design-system/crash"));
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(copy.errorTitle);
  });
});
