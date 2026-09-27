import { describe, expect, it } from "vitest";
import { gridBounds, toLatLon, toXY } from "./geo";

const F = { lat0: 39.479912, lon0: 8.571033 };

describe("geo", () => {
  it("matches the Python frame for a known point", () => {
    // simulation.geo.LocalFrame(39.479912, 8.571033).to_latlon(500, -300)
    const [lat, lon] = toLatLon(F, 500, -300);
    expect(lat).toBeCloseTo(39.479912 - 300 / 111320, 9);
    expect(lon).toBeCloseTo(8.571033 + 500 / (111320 * Math.cos((39.479912 * Math.PI) / 180)), 9);
  });

  it("round-trips", () => {
    const [lat, lon] = toLatLon(F, -812.5, 433.1);
    const [x, y] = toXY(F, lat, lon);
    expect(x).toBeCloseTo(-812.5, 6);
    expect(y).toBeCloseTo(433.1, 6);
  });

  it("grid bounds cover half a cell beyond the centres", () => {
    const [sw, ne] = gridBounds(F, [-975, -925, 975], [-975, -925, 975]);
    const [x0, y0] = toXY(F, sw[0], sw[1]);
    const [x1, y1] = toXY(F, ne[0], ne[1]);
    expect(x0).toBeCloseTo(-1000, 6);
    expect(y1).toBeCloseTo(1000, 6);
    expect(y0).toBeCloseTo(-1000, 6);
    expect(x1).toBeCloseTo(1000, 6);
  });
});
