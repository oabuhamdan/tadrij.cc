/**
 * Self-tests of the baseline fixture: each test breaks one rule and is expected to fail, while
 * its body passes, so the failure can only come from the fixture's check.
 */
import { expect, mediaHosts, test } from "./fixtures";

test("a console.error fails the test", async ({ page }) => {
  test.fail();
  await page.goto("/");
  await page.evaluate(() => {
    console.error("deliberate error for the fixture self-test");
  });
});

test("a request to a foreign host fails the test", async ({ page }) => {
  test.fail();
  // A blank page has no CSP, so the image request really leaves the page and is intercepted.
  await page.setContent('<img alt="" src="https://foreign.example/pixel.png">');
  await expect.poll(() => page.locator("img").evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(1);
});

test("a media-host request is answered locally and passes", async ({ page }) => {
  await page.setContent(`<img alt="" src="${mediaHosts().mediaBaseUrl}/id/1011/640/360">`);
  await expect.poll(() => page.locator("img").evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(1);
});
