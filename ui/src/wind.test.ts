import { describe, expect, it } from "vitest";
import { MAX_WIND, pointerToWind, windToVector } from "./wind";

describe("wind dial", () => {
  const R = 50;
  it("dragging east means the wind blows toward east, i.e. comes FROM west (270°)", () => {
    const w = pointerToWind(25, 0, R);
    expect(w.dirFrom).toBe(270);
    expect(w.speed).toBe(MAX_WIND / 2);
  });
  it("dragging up (north) means wind from south (180°)", () => {
    expect(pointerToWind(0, -R, R).dirFrom).toBe(180);
  });
  it("snaps direction to 5° and speed to 0.5 m/s, clamped to the dial", () => {
    const w = pointerToWind(-200, 3, R);
    expect(w.dirFrom % 5).toBe(0);
    expect(w.dirFrom).toBe(90);
    expect(w.speed).toBe(MAX_WIND);
    expect(pointerToWind(0.1, 0.1, R).speed).toBe(0);
  });
  it("round-trips through the drawn vector", () => {
    const [x, y] = windToVector(225, 7.5, R);
    const w = pointerToWind(x, y, R);
    expect(w.dirFrom).toBe(225);
    expect(w.speed).toBe(7.5);
  });
});
