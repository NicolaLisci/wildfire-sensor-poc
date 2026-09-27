import { expect, test } from "@playwright/test";

test("sensor sensitivity can be reset to the defaults", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  const reset = page.getByRole("button", { name: "Ripristina valori predefiniti" });
  await expect(reset).toBeDisabled();
  const slider = page.locator("label", { hasText: "Soglia di allerta PM2.5" }).locator("input[type=range]");
  await slider.fill("80");
  await expect(page.locator("label", { hasText: "Soglia di allerta PM2.5" }).locator("output")).toHaveText("80 µg/m³");
  await reset.click();
  await expect(page.locator("label", { hasText: "Soglia di allerta PM2.5" }).locator("output")).toHaveText("25 µg/m³");
  await expect(reset).toBeDisabled();
});
