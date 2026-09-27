// Study bundle (spec 2026-09-27-decision-support §8): versioned JSON, no server storage.
import type { MCResponse } from "./api";
import type { LatLon } from "./geo";
import { DEFAULT_PARAMS, type Params } from "./params";

export interface Study {
  kind: "wildfire-network-study";
  version: 1;
  created: string;
  model_version: string | null;
  name: string;
  notes: string;
  params: Params;
  nodes: LatLon[];
  gateway: LatLon;
  last_run: MCResponse | null;
  analyses: Record<string, unknown>;
}

export function makeStudy(s: Omit<Study, "kind" | "version" | "created">, now = new Date()): Study {
  return { kind: "wildfire-network-study", version: 1, created: now.toISOString(), ...s };
}

export function parseStudy(text: string): Study {
  const d = JSON.parse(text);
  if (d?.kind !== "wildfire-network-study") throw new Error("not a wildfire network study file");
  if (d.version !== 1) throw new Error(`unsupported study version ${d.version}`);
  const isLatLon = (v: unknown) => Array.isArray(v) && v.length === 2 && v.every((x) => typeof x === "number" && Number.isFinite(x));
  if (!Array.isArray(d.nodes) || !d.nodes.every(isLatLon) || !isLatLon(d.gateway)) throw new Error("invalid nodes or gateway");
  return { ...d, params: { ...DEFAULT_PARAMS, ...(d.params ?? {}) }, analyses: d.analyses ?? {}, notes: d.notes ?? "" };
}

export function studyFileName(s: Study): string {
  const slug = s.name.toLowerCase().normalize("NFD").replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "").slice(0, 40) || "study";
  return `${slug}-${s.created.slice(0, 10)}.study.json`;
}
