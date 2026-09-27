import { advanced, goTo } from "./helpers";
import { expect, test } from "@playwright/test";

test("sensor sensitivity can be reset to the defaults", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await advanced(page);
  const reset = page.getByRole("button", { name: "Ripristina valori predefiniti" });
  await expect(reset).toBeDisabled();
  await advanced(page);
  const slider = page.locator("label", { hasText: "Soglia di allerta PM2.5" }).locator("input[type=range]");
  await slider.fill("80");
  await expect(page.locator("label", { hasText: "Soglia di allerta PM2.5" }).locator("output")).toHaveText("80 µg/m³");
  await reset.click();
  await expect(page.locator("label", { hasText: "Soglia di allerta PM2.5" }).locator("output")).toHaveText("25 µg/m³");
  await expect(reset).toBeDisabled();
});

test("sensitivity number fields can be cleared and retyped", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await goTo(page, "Sensibilità");
  const steps = page.getByLabel("Passi");
  await steps.fill("");
  await expect(steps).toHaveValue("");
  await steps.pressSequentially("5");
  await expect(steps).toHaveValue("5");
  await steps.fill("");
  await page.getByRole("button", { name: "Lancia la scansione" }).click();
  await expect(page.getByText("Passi: inserisci un numero intero tra 2 e 15")).toBeVisible();
});
