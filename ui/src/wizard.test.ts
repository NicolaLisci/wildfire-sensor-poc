import { describe, expect, it } from "vitest";
import { dismissWizard, nextStep, prevStep, shouldShowWizard, WIZARD_KEY } from "./wizard";

const mem = () => {
  const m = new Map<string, string>();
  return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) };
};

describe("wizard", () => {
  it("shows on first open and stays hidden once dismissed for good", () => {
    const s = mem();
    expect(shouldShowWizard(s)).toBe(true);
    dismissWizard(s, false);
    expect(shouldShowWizard(s)).toBe(true);
    dismissWizard(s, true);
    expect(s.getItem(WIZARD_KEY)).toBe("1");
    expect(shouldShowWizard(s)).toBe(false);
  });

  it("shows when storage throws", () => {
    const bad = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } };
    expect(shouldShowWizard(bad)).toBe(true);
    expect(() => dismissWizard(bad, true)).not.toThrow();
  });

  it("steps forward to the end and back to the start", () => {
    expect(nextStep(0, 5)).toBe(1);
    expect(nextStep(4, 5)).toBeNull();
    expect(prevStep(0)).toBe(0);
    expect(prevStep(3)).toBe(2);
  });
});
