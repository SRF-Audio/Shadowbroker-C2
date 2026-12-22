import { test, expect } from "@playwright/test";

test("app shell loads and renders the map", async ({ page }, info) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));

  const response = await page.goto("/");
  expect(response?.ok()).toBe(true);
  await expect(page.locator("canvas").first()).toBeVisible({ timeout: 30000 });

  await info.attach("final-view", {
    body: await page.screenshot({ fullPage: true }),
    contentType: "image/png",
  });
  expect(errors).toEqual([]);
});
