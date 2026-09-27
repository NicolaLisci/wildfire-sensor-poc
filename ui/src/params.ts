import type { Partial } from "./api";

export const SIBIRI = { lat: 39.479912, lon: 8.571033, name: "Sibiri, Sardinia" };

export type Placement = "hex" | "square" | "random" | "risk_based" | "optimized";
export type NodeType = "fusion" | "pms5003" | "bme688";
export type Precision = "fast" | "balanced" | "high" | "fixed";
export const HALF_WIDTH: Record<Exclude<Precision, "fixed">, number> = { fast: 0.05, balanced: 0.02, high: 0.01 };

export interface Params {
  centerLat: number;
  centerLon: number;
  placeName: string;
  radius: number;
  nodeType: NodeType;
  nodeCount: number;
  placement: Placement;
  windMode: "fixed" | "random" | "era5";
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
  precision: Precision;
  realVegetation: boolean;
  slopeEffect: boolean;
  terrainRadio: boolean;
  fireHistory: boolean;
  camsBackground: boolean;
}

export const DEFAULT_PARAMS: Params = {
  centerLat: SIBIRI.lat,
  centerLon: SIBIRI.lon,
  placeName: SIBIRI.name,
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
  precision: "balanced",
  realVegetation: true,
  slopeEffect: true,
  terrainRadio: true,
  fireHistory: true,
  camsBackground: true,
};

/** Partial V1 config sent to the API; every value set here is recorded as an assumption. */
export function toConfig(p: Params): Partial {
  return {
    area: { center_lat: p.centerLat, center_lon: p.centerLon, name: p.placeName, radius_m: p.radius },
    ignition: { model: p.ignition, fire_history: p.fireHistory },
    weather: { model: p.windMode === "fixed" ? "fixed" : p.windMode === "era5" ? "era5" : "monte_carlo", wind_dir_deg: p.windDir, wind_speed_ms: p.windSpeed },
    plume: { ground_fraction: p.groundFraction },
    fire: { fuel_model: p.realVegetation ? "landcover" : "uniform", slope_effect: p.slopeEffect },
    radio: { model: p.terrainRadio ? "terrain_lora" : "simple_lora" },
    sensors: { node_type: p.nodeType, pms: { pm_threshold_ug_m3: p.pmThreshold, gain: p.pmGain, background_source: p.camsBackground ? "cams" : "assumed" }, bme: { voc_threshold: p.vocThreshold } },
    detection: { target_minutes: p.target },
    monte_carlo: p.precision === "fixed"
      ? { mode: "fixed", scenarios: p.scenarios }
      : { mode: "adaptive", target_half_width: HALF_WIDTH[p.precision], min_scenarios: 500, max_scenarios: 20000 },
    placement: { strategy: p.placement, node_count: p.nodeCount, optimized: { target_probability: p.targetProbability } },
  };
}

export const COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
export const compass = (deg: number) => COMPASS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];

export const isSibiri = (p: Params) => Math.abs(p.centerLat - SIBIRI.lat) < 1e-4 && Math.abs(p.centerLon - SIBIRI.lon) < 1e-4;
