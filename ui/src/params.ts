import type { Partial } from "./api";

export const CENTER: [number, number] = [39.479912, 8.571033];

export type Placement = "hex" | "square" | "random" | "risk_based" | "optimized";
export type NodeType = "fusion" | "pms5003" | "bme688";

export interface Params {
  radius: number;
  nodeType: NodeType;
  nodeCount: number;
  placement: Placement;
  windMode: "fixed" | "random";
  windDir: number;
  windSpeed: number;
  ignition: "uniform" | "risk_based";
  pmThreshold: number;
  vocThreshold: number;
  pmGain: number;
  groundFraction: number;
  target: number;
  targetProbability: number;
  scenarios: number;
}

export const DEFAULT_PARAMS: Params = {
  radius: 1000,
  nodeType: "fusion",
  nodeCount: 25,
  placement: "hex",
  windMode: "fixed",
  windDir: 270,
  windSpeed: 5,
  ignition: "uniform",
  pmThreshold: 25,
  vocThreshold: 30,
  pmGain: 1,
  groundFraction: 0.02,
  target: 10,
  targetProbability: 0.9,
  scenarios: 10000,
};

/** Partial V1 config sent to the API; every value set here is recorded as an assumption. */
export function toConfig(p: Params): Partial {
  return {
    area: { radius_m: p.radius },
    ignition: { model: p.ignition },
    weather: { model: p.windMode === "fixed" ? "fixed" : "monte_carlo", wind_dir_deg: p.windDir, wind_speed_ms: p.windSpeed },
    plume: { ground_fraction: p.groundFraction },
    sensors: { node_type: p.nodeType, pms: { pm_threshold_ug_m3: p.pmThreshold, gain: p.pmGain }, bme: { voc_threshold: p.vocThreshold } },
    detection: { target_minutes: p.target },
    monte_carlo: { scenarios: p.scenarios },
    placement: { strategy: p.placement, node_count: p.nodeCount, optimized: { target_probability: p.targetProbability } },
  };
}

export const COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
export const compass = (deg: number) => COMPASS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
