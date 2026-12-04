/**
 * Accessibility sweep: every router route (table in `sweepRoutes.ts`) opened as the right seeded
 * role in the project's language must have no serious or critical axe violation, and the shell's
 * skip link must be the first Tab stop with every focused element visible. Read-only: it signs in
 * and looks, so the seeded data is unchanged.
 */
import type { Page } from "@playwright/test";
import { expect, expectNoSeriousA11yViolations, test } from "./fixtures";
import { SWEEP_ACCOUNTS, SWEEP_ROUTES, type SweepRole } from "./sweepRoutes";

const DEMO_PASSWORD = process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";
const TAB_STOPS = 6;

async function signInAs(page: Page, role: Exclude<SweepRole, "visitor">): Promise<void> {
  const { token } = (await (await page.request.get("/api/csrf")).json()) as { token: string };
  const response = await page.request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": token },
    data: { email: SWEEP_ACCOUNTS[role], password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

/** Opens a URL and waits until its loading skeleton and network are done. */
async function openAndSettle(page: Page, url: string): Promise<void> {
  await page.goto(url);
  await page.waitForLoadState("networkidle");
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
  await expect(page.locator("main, [role='main']").first()).toBeVisible();
}

for (const route of SWEEP_ROUTES) {
  test(`${route.role} opens ${route.url} without serious accessibility violations`, async ({ page }) => {
    if (route.role !== "visitor") await signInAs(page, route.role);
    await openAndSettle(page, route.url);
    await expectNoSeriousA11yViolations(page);
  });
}

test("Tab from the page start reaches the skip link and every focused element is visible", async ({ page }) => {
  await openAndSettle(page, "/roadmaps");
  await page.keyboard.press("Tab");
  const skip = page.locator("a[href='#main']");
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await skip.press("Enter");
  await expect(page.locator("#main")).toBeFocused();

  await page.goto("/roadmaps");
  await page.waitForLoadState("networkidle");
  for (let stop = 0; stop < TAB_STOPS; stop += 1) {
    await page.keyboard.press("Tab");
    const box = await page.evaluate(() => {
      const rect = document.activeElement?.getBoundingClientRect();
      return rect ? { width: rect.width, height: rect.height, top: rect.top, bottom: rect.bottom } : null;
    });
    expect(box, `Tab stop ${stop + 1} has a focused element`).not.toBeNull();
    expect(box?.width, `Tab stop ${stop + 1} has width`).toBeGreaterThan(0);
    expect(box?.height, `Tab stop ${stop + 1} has height`).toBeGreaterThan(0);
    expect(box?.bottom, `Tab stop ${stop + 1} is on screen`).toBeGreaterThan(0);
  }
});
