import { expect, test } from "@playwright/test";

test("optimized placement shows live progress and ends with a layout", async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
  await page.getByLabel("Posizionamento").selectOption("optimized");
  await page.getByRole("button", { name: "Trova il layout minimo" }).click();
  const status = page.locator(".optimizer-progress");
  await expect(status).toBeVisible();
  await expect(status).toContainText(/Valutazione|sensori posizionati/);
  await expect(status).toHaveCount(0, { timeout: 150_000 });
  await expect(page.locator(".optimizer")).toContainText("Ottimizzatore:");
  expect(await page.locator(".leaflet-marker-icon .node").count()).toBeGreaterThan(0);
});
