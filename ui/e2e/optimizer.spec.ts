import { advanced, goTo } from "./helpers";
import { expect, test } from "@playwright/test";

test("optimized placement shows live progress and ends with a layout", async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
  await advanced(page);
  await page.getByLabel("Posizionamento").selectOption("optimized");
  await page.getByRole("button", { name: "Trova il layout minimo" }).click();
  // progress lives inside the placement button, with a percentage
  const button = page.locator("button.place-button");
  await expect(button).toContainText(/Posizionamento… \d+%/);
  await expect(page.locator(".place-status")).toContainText(/Valutazione|sensori posizionati/);
  await expect(button).toContainText("Trova il layout minimo", { timeout: 150_000 });
  await expect(page.locator(".optimizer")).toContainText("Ottimizzatore:");
  expect(await page.locator(".leaflet-marker-icon .node").count()).toBeGreaterThan(0);
});
