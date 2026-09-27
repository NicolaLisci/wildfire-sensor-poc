import { advanced, goTo } from "./helpers";
import { expect, test, type Page } from "@playwright/test";

async function open(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
}

test("results lead with the end-to-end outcome, its confidence and the funnel", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  const chip = page.locator(".results-chip");
  await expect(chip).toContainText("allerte end-to-end entro 10 min");
  await expect(chip).toContainText("±");
  await chip.getByRole("button", { name: "Dettagli" }).click();
  const drawer = page.getByRole("dialog", { name: "Risultati della simulazione" });
  await expect(drawer.locator(".outcome")).toContainText("IC 95%");
  await expect(drawer.locator(".outcome")).toContainText("fermato"); // adaptive precision is the default
  await expect(drawer.locator(".funnel")).toContainText("Allerta end-to-end");
  await expect(drawer.locator(".risks")).toContainText("non è calibrata sul campo");
  await expect(drawer.locator(".false-alarms")).toContainText("ore della stagione degli incendi");
});

test("failure-cause layer shows its legend", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  await page.getByLabel("Perché gli incendi vengono persi").check();
  await expect(page.locator(".cause-legend")).toContainText("Allerta non consegnata via radio");
});

test("tornado ranks the assumptions and lists what to measure next", async ({ page }) => {
  test.setTimeout(180_000);
  await open(page);
  await goTo(page, "Sensibilità");
  await page.getByRole("button", { name: "Classifica le assunzioni" }).click();
  await expect(page.locator(".tornado-rows li")).toHaveCount(7, { timeout: 150_000 });
  await expect(page.locator(".priorities li").first()).toContainText(/ALTA|MEDIA|BASSA/);
});

test("design the network: goal and budget give a verdict and a network on the map", async ({ page }) => {
  test.setTimeout(240_000);
  await open(page);
  await page.getByLabel("Budget (€)").fill("4000");
  await page.getByRole("button", { name: "Progetta la rete" }).click();
  await expect(page.locator(".verdict-badge")).toHaveText(/Fattibile|Al limite|Non fattibile/, { timeout: 220_000 });
  await expect(page.locator(".design .verdict")).toContainText("IC 95%");
  await page.getByRole("button", { name: "Tutti i dettagli" }).click();
  await expect(page.getByRole("dialog", { name: "Risultati della simulazione" })).toContainText("Allerta end-to-end");
});

test("a study can be exported and imported back", async ({ page }) => {
  await open(page);
  await page.locator("label", { hasText: "Raggio di studio" }).locator("input[type=range]").fill("1500");
  await advanced(page);
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Esporta studio" }).click()]);
  const path = await download.path();
  expect(download.suggestedFilename()).toMatch(/\.study\.json$/);
  await page.reload();
  await expect(page.locator("label", { hasText: "Raggio di studio" }).locator("output")).toHaveText("1.000 m");
  await advanced(page);
  await page.locator(".file-btn input[type=file]").setInputFiles(path!);
  await expect(page.locator(".study .hint")).toContainText("Studio caricato");
  await expect(page.locator("label", { hasText: "Raggio di studio" }).locator("output")).toHaveText("1.500 m");
});

test("local ERA5 climate drives the wind for Sibiri", async ({ page }) => {
  await open(page);
  await advanced(page);
  await page.getByRole("radio", { name: "Clima locale" }).click();
  await expect(page.locator(".params")).toContainText(/ERA5-Land 2015–20\d\d/);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  await page.locator(".results-chip").getByRole("button", { name: "Dettagli" }).click();
  await expect(page.locator(".risks")).not.toContainText("climatologia locale");
});

test("territory data: toggles in the panel and layers on the map", async ({ page }) => {
  await open(page);
  await advanced(page);
  await expect(page.locator(".territory")).toContainText("ESA WorldCover 10 m");
  await page.getByLabel("Incendi passati (EFFIS)").check();
  await expect(page.locator(".map-legend")).toContainText("aree bruciate dal");
  await page.getByLabel("Vegetazione (WorldCover)").check();
  await expect(page.locator(".veg-legend")).toContainText("Bosco");
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  await page.locator(".results-chip").getByRole("button", { name: "Dettagli" }).click();
  await expect(page.locator(".risks")).not.toContainText("ignora il terreno");
});
