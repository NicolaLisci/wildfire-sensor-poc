import { expect, test } from "@playwright/test";

test.use({ viewport: { width: 390, height: 844 } });

test("phone: map goes full screen during a Monte Carlo run and back", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
  await page.getByRole("button", { name: "Mappa a schermo intero" }).click();
  const box = await page.locator(".map-wrap").boundingBox();
  expect(Math.round(box!.width)).toBe(390);
  expect(Math.round(box!.height)).toBe(844);
  await page.locator(".map-full-actions").getByRole("button", { name: "Lancia simulazione" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  await page.getByRole("button", { name: "Esci dallo schermo intero" }).click();
  expect(Math.round((await page.locator(".map-wrap").boundingBox())!.height)).toBeLessThan(844);
});

test("phone: single fire playback has its controls on the full-screen map", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
  await page.getByRole("tab", { name: "Singolo incendio" }).click();
  await page.getByRole("button", { name: "Simula questo incendio" }).click();
  await page.getByRole("button", { name: "Mappa a schermo intero" }).click();
  const mini = page.locator(".mini-player");
  await expect(mini).toBeVisible();
  await expect(mini.getByRole("button", { name: /Pausa|Avvia/ })).toBeVisible();
  await expect(mini).toContainText("min");
});
