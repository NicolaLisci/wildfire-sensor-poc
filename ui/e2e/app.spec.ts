import { advanced, goTo } from "./helpers";
import { expect, test, type Page } from "@playwright/test";

async function open(page: Page, { keepWizard = false } = {}) {
  await page.goto("/");
  if (!keepWizard) await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
}

test("wizard opens on first visit and can be dismissed for good", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("dialog", { name: "Cosa fa questo simulatore" })).toBeVisible();
  await page.getByRole("button", { name: "Avanti" }).click();
  await expect(page.getByRole("heading", { name: "La mappa è la tua rete" })).toBeVisible();
  await page.keyboard.press("Escape");
  await page.reload();
  await expect(page.locator(".wizard")).toHaveCount(0);
});

test("Monte Carlo run shows the summary and the details on demand", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  const chip = page.locator(".results-chip");
  await expect(chip).toContainText("allerte end-to-end entro 10 min");
  await chip.getByRole("button", { name: "Dettagli" }).click();
  const drawer = page.getByRole("dialog", { name: "Risultati della simulazione" });
  await expect(drawer).toContainText("Salvato come run");
  await page.keyboard.press("Escape");
  await expect(drawer).toHaveCount(0);
});

test("desktop fills the window without a page scrollbar", async ({ page }) => {
  await open(page);
  const { sh, vh, sw, vw } = await page.evaluate(() => ({ sh: document.documentElement.scrollHeight, vh: innerHeight, sw: document.documentElement.scrollWidth, vw: innerWidth }));
  expect(sh).toBeLessThanOrEqual(vh);
  expect(sw).toBeLessThanOrEqual(vw);
});

test("phone layout has no horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);
  const { sw, vw } = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, vw: innerWidth }));
  expect(sw).toBeLessThanOrEqual(vw);
});

test("map layer toggles do not move when layers are enabled", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  const tops = () => page.locator(".layer-toggles input").evaluateAll((els) => els.map((e) => Math.round(e.getBoundingClientRect().top)));
  const before = await tops();
  for (const name of ["Buchi di copertura", "Inneschi simulati"]) await page.getByLabel(name).check();
  expect(await tops()).toEqual(before);
});

test("the right panel says when more settings are below", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 700 });
  await open(page);
  await expect(page.getByRole("button", { name: /Altri parametri sotto/ })).toBeVisible();
  await expect(page.locator(".panel-actions").getByRole("button", { name: "Valuta la rete sulla mappa" })).toBeVisible();
});

test.describe("sensor node page", () => {
  test.beforeEach(async ({ page }) => {
    await open(page);
    await goTo(page, "Nodo sensore");
    await expect(page.locator("button.badge3d")).toHaveCount(11);
  });

  test("clicking a part badge opens a readable detail card", async ({ page }) => {
    // the model auto-rotates, so badges never stand still: dispatch the click on the element
    await page.locator("button.badge3d", { hasText: /^8/ }).dispatchEvent("click");
    const card = page.getByRole("dialog", { name: "Plantower PMS5003" });
    await expect(card).toContainText("50 × 38 × 21 mm");
    // stacked layout: title, then description, then facts, top to bottom
    const head = await card.locator(".part-card-head").boundingBox();
    const facts = await card.locator("dl").boundingBox();
    const cardBox = await card.boundingBox();
    expect(head!.y + head!.height).toBeLessThanOrEqual(facts!.y);
    expect(facts!.width).toBeGreaterThan(cardBox!.width * 0.8);
  });

  test("no 3D badge is drawn over the detail card", async ({ page }) => {
    await page.locator("button.badge3d", { hasText: /^2/ }).dispatchEvent("click");
    const card = page.locator(".part-card");
    await expect(card).toBeVisible();
    const overlaps = await card.evaluate((el) => {
      const r = el.getBoundingClientRect();
      let bad = 0;
      for (let x = r.left + 4; x < r.right - 2; x += 8) for (let y = r.top + 4; y < r.bottom - 2; y += 8) {
        const top = document.elementFromPoint(x, y);
        if (top && !el.contains(top)) bad++;
      }
      return bad;
    });
    expect(overlaps).toBe(0);
  });

  test("a component row selects the same part in the model", async ({ page }) => {
    await page.locator("table.parts tbody tr", { hasText: "Bosch BME688" }).click();
    await expect(page.getByRole("dialog", { name: "Bosch BME688" })).toBeVisible();
  });
});

test("a long Monte Carlo run shows its progress as a percentage", async ({ page }) => {
  test.setTimeout(120_000);
  await open(page);
  await advanced(page);
  await page.getByLabel("Precisione").selectOption("fixed");
  await page.getByLabel("Scenari").selectOption("100000");
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".panel-actions").getByText(/Simulazione in corso… \d+%/)).toBeVisible();
  await expect(page.locator(".results-chip.running")).toContainText("%");
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end entro 10 min", { timeout: 110_000 });
});
