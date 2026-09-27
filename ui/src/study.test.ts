import { describe, expect, it } from "vitest";
import { DEFAULT_PARAMS } from "./params";
import { makeStudy, parseStudy, studyFileName } from "./study";

const base = { model_version: "1.3.0", name: "Sibiri, Sardinia", notes: "first pass", params: DEFAULT_PARAMS, nodes: [[39.48, 8.57]] as [number, number][], gateway: [39.48, 8.571] as [number, number], last_run: null, analyses: {} };

describe("study bundle", () => {
  it("round-trips through JSON", () => {
    const s = makeStudy(base, new Date("2026-09-27T12:00:00Z"));
    expect(parseStudy(JSON.stringify(s))).toEqual(s);
    expect(studyFileName(s)).toBe("sibiri-sardinia-2026-09-27.study.json");
  });
  it("fills missing params from defaults (older files)", () => {
    const s = { ...makeStudy(base), params: { radius: 500 } };
    expect(parseStudy(JSON.stringify(s)).params.target).toBe(DEFAULT_PARAMS.target);
  });
  it("rejects other files", () => {
    expect(() => parseStudy('{"hello": 1}')).toThrow();
    expect(() => parseStudy(JSON.stringify({ ...makeStudy(base), nodes: [["a", 1]] }))).toThrow();
  });
});
