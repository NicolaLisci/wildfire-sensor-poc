import { advanced, goTo } from "./helpers";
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
  await page.locator(".map-full-actions").getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  await page.getByRole("button", { name: "Esci dallo schermo intero" }).click();
  expect(Math.round((await page.locator(".map-wrap").boundingBox())!.height)).toBeLessThan(844);
});

test("phone: single fire playback has its controls on the full-screen map", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
  await goTo(page, "Singolo incendio");
  await page.getByRole("button", { name: "Simula questo incendio" }).click();
  await page.getByRole("button", { name: "Mappa a schermo intero" }).click();
  const mini = page.locator(".mini-player");
  await expect(mini).toBeVisible();
  await expect(mini.getByRole("button", { name: /Pausa|Avvia/ })).toBeVisible();
  await expect(mini).toContainText("min");
});

test("phone: the results drawer can be closed (not covered by the map buttons)", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await page.locator(".results-chip").getByRole("button", { name: "Dettagli" }).click();
  const drawer = page.getByRole("dialog", { name: "Risultati della simulazione" });
  await expect(drawer).toBeVisible();
  await drawer.getByRole("button", { name: "Chiudi" }).click({ timeout: 5000 });
  await expect(drawer).toHaveCount(0);
});

test("phone: tapping a sensor offers to remove it", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  const nodes = page.locator(".leaflet-marker-icon .node");
  await expect(nodes).toHaveCount(25);
  await page.locator(".leaflet-marker-icon", { has: page.locator(".node", { hasText: /^1$/ }) }).dispatchEvent("click");
  await page.getByRole("button", { name: "Rimuovi sensore" }).click();
  await expect(nodes).toHaveCount(24);
  await expect(page.locator(".params")).toContainText("tocca un sensore per rimuoverlo");
});
