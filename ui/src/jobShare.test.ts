import { describe, expect, it } from "vitest";
import { jobShare } from "./components/ParametersPanel";

describe("optimizer progress share", () => {
  it("maps phases onto one bar", () => {
    expect(jobShare(null, 0.9)).toBe(0);
    expect(jobShare({ phase: "training", done: 50, total: 100 }, 0.9)).toBeCloseTo(0.225);
    expect(jobShare({ phase: "validation", done: 100, total: 100 }, 0.9)).toBeCloseTo(0.9);
    expect(jobShare({ phase: "adding", p_validation: 0.9 }, 0.9)).toBeCloseTo(1);
  });
});
