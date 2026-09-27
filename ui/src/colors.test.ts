import { describe, expect, it } from "vitest";
import { detectionColor, smokeColor } from "./colors";

describe("colors", () => {
  it("detection ramp is monotone light to dark", () => {
    const lum = (c: number[]) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    expect(lum(detectionColor(0))).toBeGreaterThan(lum(detectionColor(0.5)));
    expect(lum(detectionColor(0.5))).toBeGreaterThan(lum(detectionColor(1)));
    expect(detectionColor(2)).toEqual(detectionColor(1));
  });
  it("keeps thin smoke transparent", () => {
    expect(smokeColor(1)[3]).toBe(0);
    expect(smokeColor(500)[3]).toBeGreaterThan(100);
  });
});
