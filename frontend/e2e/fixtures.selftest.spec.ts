/**
 * Self-tests of the baseline fixture: each test breaks one rule and is expected to fail, while
 * its body passes, so the failure can only come from the fixture's check.
 */
import { expect, mediaHosts, test, waitForFiniteAnimations } from "./fixtures";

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

test("axe waits for finite animations and ignores endless ones", async ({ page }) => {
  await page.setContent(`<style>
    @keyframes fade { from { opacity: 0.2 } to { opacity: 1 } }
    @keyframes spin { to { transform: rotate(1turn) } }
    #fade { animation: fade 400ms linear }
    #spin { animation: spin 1s linear infinite }
  </style><div id="fade">fading in</div><div id="spin">spinning</div>`);
  const running = () => page.evaluate(() => document.getAnimations().filter((a) => a.effect?.getComputedTiming().iterations !== Infinity).length);
  expect(await running()).toBe(1);
  await waitForFiniteAnimations(page);
  expect(await running()).toBe(0);
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(1);
});
