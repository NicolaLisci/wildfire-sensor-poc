import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const SRC = dirname(fileURLToPath(import.meta.url));
import { describe, expect, it } from "vitest";
import { IT, translate } from "./i18n.tsx";
import { WIZARD_STRINGS } from "./components/Wizard";
import { NODE_STRINGS } from "./components/NodePage";
import { CAUSE_LABEL, RISK_LABEL } from "./components/ResultsPanel";
import { PARAM_LABEL } from "./components/Tornado";

function sources(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? sources(join(dir, e.name)) : /\.tsx?$/.test(e.name) && !e.name.endsWith(".test.ts") ? [join(dir, e.name)] : [],
  );
}

describe("i18n", () => {
  it("has an Italian translation for every UI string", () => {
    const keys = new Set<string>();
    for (const f of sources(SRC)) {
      for (const m of readFileSync(f, "utf8").matchAll(/\bt\(\s*"((?:[^"\\]|\\.)*)"/g)) keys.add(m[1]);
    }
    expect(keys.size).toBeGreaterThan(50);
    // keys reached through variables
    ["Hexagonal grid", "Square grid", "Random", "Near roads and buildings", "Optimized (greedy)", "N", "NE", "E", "SE", "S", "SW", "W", "NW",
      "PM2.5 alert threshold", "VOC proxy threshold", "PM sensor gain", "Smoke reaching the ground", "Wind speed (fixed wind)",
      "Number of sensors (re-placed, spacing follows)", "Radio path-loss exponent", "Street map", "Satellite", "Topographic", ...WIZARD_STRINGS, ...NODE_STRINGS, ...Object.values(CAUSE_LABEL), ...Object.values(RISK_LABEL), ...Object.values(PARAM_LABEL), "HIGH", "MEDIUM", "LOW", "assumed", "literature", "precision reached", "maximum scenarios", "budget below one sensor plus the gateway", "Tree cover", "Shrubland (macchia)", "Grassland", "Cropland", "Built-up", "Bare ground", "Water"].forEach((k) => keys.add(k));
    const missing = [...keys].filter((k) => !(k in IT));
    expect(missing).toEqual([]);
  });

  it("interpolates and falls back to English", () => {
    expect(translate("en", "Place {n} sensors", { n: 25 })).toBe("Place 25 sensors");
    expect(translate("it", "Place {n} sensors", { n: 25 })).toBe("Posiziona 25 sensori");
  });

  it("formats numbers per locale", async () => {
    const { fmtNum } = await import("./i18n.tsx");
    expect(fmtNum("it", 1234.5, 1)).toBe("1.234,5");
    expect(fmtNum("en", 1234.5, 1)).toBe("1,234.5");
  });
});
