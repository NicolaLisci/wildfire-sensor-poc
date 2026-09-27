import { advanced, goTo } from "./helpers";
import { expect, test, type Locator, type Page } from "@playwright/test";

// Rule: nothing changes size while the user interacts with it.
const size = async (l: Locator) => {
  const b = await l.boundingBox();
  return { w: Math.round(b!.width), h: Math.round(b!.height) };
};

async function open(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.locator(".leaflet-marker-icon .node")).toHaveCount(25);
}

test("wizard keeps its size on every step", async ({ page }) => {
  await page.goto("/");
  const dlg = page.locator(".wizard");
  const first = await size(dlg);
  for (let i = 0; i < 4; i++) {
    await page.getByRole("button", { name: "Avanti" }).click();
    expect(await size(dlg)).toEqual(first);
  }
});

for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  test(`wind rose keeps its size while dragged (${viewport.width}px)`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await open(page);
    if (viewport.width < 900) await page.getByRole("button", { name: "Vento" }).click(); // phones: the rose lives in the wind sheet
    const dial = page.locator(".wind-dial");
    await dial.scrollIntoViewIfNeeded();
    const before = await size(dial);
    const svg = await dial.locator("svg").boundingBox();
    const cx = svg!.x + svg!.width / 2, cy = svg!.y + svg!.height / 2;
    await page.mouse.move(cx + 2, cy + 2);
    await page.mouse.down();
    for (const [dx, dy] of [[45, 0], [0, -45], [-12, 30], [-45, -45], [3, 3]]) {
      await page.mouse.move(cx + dx, cy + dy);
      expect(await size(dial)).toEqual(before);
    }
    await page.mouse.up();
  });
}

test("results summary keeps its size when inputs change", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  const chip = page.locator(".results-chip");
  await expect(chip).toContainText("allerte end-to-end");
  const before = await size(chip);
  await advanced(page);
  await page.getByRole("radio", { name: "Casuale per incendio" }).click();
  await expect(chip).toContainText("input modificati");
  expect(await size(chip)).toEqual(before);
});

test("map layer box keeps its size when layers change", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Valuta la rete sulla mappa" }).click();
  await expect(page.locator(".results-chip")).toContainText("allerte end-to-end");
  const box = page.locator(".map-legend");
  const before = await size(box);
  for (const name of ["Buchi di copertura", "Inneschi simulati", "Heatmap di rilevamento"]) {
    await page.getByLabel(name).click();
    expect(await size(box)).toEqual(before);
  }
});

test("part detail card keeps its size across parts", async ({ page }) => {
  await open(page);
  await goTo(page, "Nodo sensore");
  await expect(page.locator("button.badge3d")).toHaveCount(11);
  await page.locator("button.badge3d", { hasText: /^1$/ }).dispatchEvent("click");
  const card = page.locator(".part-card");
  const before = await size(card);
  for (let i = 0; i < 10; i++) {
    await card.getByRole("button", { name: "Parte successiva" }).click();
    expect(await size(card)).toEqual(before);
  }
});
