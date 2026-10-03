export const EVALUATE_LAYOUT = "Valuta layout";
export const OPTIMIZE_POSITIONS = "Ottimizza posizioni";

import type { Page } from "@playwright/test";

export async function goTo(page: Page, name: string) {
  await page.getByRole("button", { name: /Approfondisci/ }).click();
  await page.getByRole("menuitem", { name: new RegExp(name) }).click();
}

export async function advanced(page: Page) {
  const d = page.locator("details.advanced-settings");
  if (!(await d.evaluate((el) => (el as HTMLDetailsElement).open))) await d.locator("summary").click();
}
