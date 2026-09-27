import type { LatLon } from "./geo";

export type Partial = Record<string, any>;

export interface Metrics {
  n_scenarios: number;
  n_nodes: number;
  p_detection: number;
  p_within: Record<string, number>;
  p_alert: number;
  p_alert_within_target: number;
  median_min: number | null;
  p90_min: number | null;
  mean_confidence: number | null;
  target_minutes: number;
  mean_pdr: number | null;
  coverage_share: number;
  ci95?: { confidence: number; p_detection: [number, number]; p_within: Record<string, [number, number]>; p_alert: [number, number]; p_alert_within_target: [number, number] };
  adaptive?: { stopped_at: number; target_half_width: number; achieved_half_width: number; reason: string; max_scenarios: number };
}

export type FailureCause = "no_detection" | "late" | "radio";

export interface Cost {
  hardware_per_node: number;
  deployment_per_node: number;
  gateway: number;
  total: number;
  per_km2: number | null;
  per_protected_ha: number | null;
  protected_km2: number;
}

export interface Grid {
  xs: number[];
  ys: number[];
}

export interface MCResults {
  metrics: Metrics;
  latency_hist: { edges_min: number[]; counts: number[]; undetected: number };
  ignitions: { x: number[]; y: number[]; t_min: (number | null)[]; node: number[] };
  heatmap: Grid & { p: (number | null)[][]; cell_m: number };
  node_contribution: number[];
  coverage_gaps: [number, number][];
  pdr_per_node: number[];
  cost: Cost;
  risk_provenance: string;
  nodes: { lat: number; lon: number }[];
  failures?: { share: Record<FailureCause, number>; of_failures: Record<FailureCause, number>; total: number };
  failure_map?: Grid & { causes: FailureCause[]; share: Record<FailureCause, (number | null)[][]> };
  funnel?: { detection_within_target: number; delivery_given_detection: number | null; end_to_end: number };
  risks?: { key: string }[];
  background?: { median: number; p90: number; p99: number; share_hours_over_alert: number; hours_per_season_over_alert: number; period: [string, string]; grid_lat: number; grid_lon: number; distance_km: number } | null;
  data_sources?: { source_id: string }[];
}

export interface TornadoRow { parameter: string; low: number; high: number; metric_low: number; metric_high: number; effect: number; provenance: string; priority: "HIGH" | "MEDIUM" | "LOW"; experiment: string }
export interface TornadoResult { metric: string; base: number; scenarios: number; rows: TornadoRow[] }
export interface RobustnessResult { metric: string; sets: number; scenarios: number; median: number; p10: number; p90: number; samples: { values: Record<string, number>; metric: number }[] }
export interface FeasibilityResult {
  verdict: "feasible" | "borderline" | "not_feasible";
  reason: string | null;
  inputs: { target_minutes: number; required: number; budget_eur: number; node_type: string };
  per_node_eur: number; gateway_eur: number; max_nodes_in_budget: number;
  network: { sensors: number; gateways?: number; cost_total: number; nodes: LatLon[] };
  outcome: { end_to_end: number; ci95: [number, number]; detection_within_target: number | null; delivery_given_detection: number | null; scenarios: number } | null;
  failures?: MCResults["failures"];
  limiting_factor: FailureCause | null;
  cost_curve: { sensors: number; cost_total: number; p_validation: number; non_dominated: boolean }[];
  run_id?: string;
}

export interface MCResponse {
  run_id?: string;
  results: MCResults;
  notice: string;
  trace?: { n: number; p_within_target: number; p_validation: number }[] | null;
}

export interface SingleResponse {
  t: number[];
  threshold: number;
  frames: { t: number; conc: number[][] }[];
  grid: Grid & { cell_m: number };
  readings: { node: number; conc: number[]; pm25: number[] | null; voc: number[] | null; score: number[] }[];
  alerts: { node: number; alert_t: number | null; confidence: number; pdr: number }[];
  alert_time_s: number | null;
  nodes: LatLon[];
  fire_area_m2: number[] | null;
}

export interface SensitivityRow {
  value: number;
  p_within_target: number;
  p_detection: number;
  median_min: number | null;
  p_alert: number;
  n_nodes: number;
  cost_total: number;
}

export interface CompareRow {
  name: string;
  run_id: string;
  nodes: number;
  cost_total: number;
  cost_per_km2: number | null;
  coverage_share: number;
  p_detection: number;
  p_within_target: number;
  p_within: Record<string, number>;
  median_min: number | null;
  p90_min: number | null;
  p_alert: number;
  mean_pdr: number | null;
}

async function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });
  if (!r.ok) {
    let detail = `${r.status} ${r.statusText}`;
    try {
      const j = await r.json();
      detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      /* keep status text */
    }
    throw new Error(detail);
  }
  return r.json();
}

export interface JobProgress {
  phase?: "training" | "validation" | "adding" | "montecarlo" | "analysis" | "optimizing" | "validating";
  step?: number;
  steps?: number;
  done?: number;
  total?: number;
  n?: number;
  p_validation?: number;
  nodes?: [number, number][];
}

export interface Job<T> {
  id: string;
  status: "queued" | "running" | "done" | "error" | "cancelled";
  progress: JobProgress;
  result: T | null;
  error: string | null;
}

export interface Climatology { name: string; source_id: string; grid_lat: number; grid_lon: number; period: [string, string]; fetched: string; distance_km: number }

export interface Place {
  name: string;
  lat: number;
  lon: number;
}

export const api = {
  geocode: async (q: string, lang: string): Promise<Place[]> => {
    const r = await fetch(`/api/geocode?q=${encodeURIComponent(q)}&lang=${lang}`);
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText);
    return r.json();
  },
  defaults: async () => (await fetch("/api/config/default")).json(),
  placement: (config: Partial, gateway?: LatLon) => post<{ nodes: LatLon[]; trace: MCResponse["trace"] }>("/api/placement", { config, gateway }),
  montecarlo: (config: Partial, nodes: LatLon[], gateway: LatLon) => post<MCResponse>("/api/simulate/montecarlo", { config, nodes, gateway }),
  single: (config: Partial, nodes: LatLon[], gateway: LatLon, ignition: LatLon) =>
    post<SingleResponse>("/api/simulate/single", { config, nodes, gateway, ignition, frame_every_s: 30, grid_cell_m: 25 }),
  sensitivity: (config: Partial, nodes: LatLon[], gateway: LatLon, parameter: string, values: number[], scenarios: number) =>
    post<{ rows: SensitivityRow[] }>("/api/sensitivity", { config, nodes, gateway, parameter, values, scenarios }),
  compare: (configs: { name: string; config: Partial; nodes: LatLon[]; gateway: LatLon }[], scenarios: number) =>
    post<{ rows: CompareRow[] }>("/api/compare", { configs, scenarios }),
  startPlacementJob: (config: Partial, gateway?: LatLon) => post<{ job_id: string }>("/api/jobs/placement", { config, gateway }),
  job: async <T,>(id: string): Promise<Job<T>> => {
    const r = await fetch(`/api/jobs/${id}`);
    if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
    return r.json();
  },
  cancelJob: (id: string) => fetch(`/api/jobs/${id}`, { method: "DELETE" }),
  climatology: async (lat: number, lon: number): Promise<{ climatology: Climatology | null; can_fetch: boolean }> => (await fetch(`/api/climatology?lat=${lat}&lon=${lon}`)).json(),
  territory: (config: Partial, which: "relief" | "vegetation" | "fires") => post<any>(`/api/layers/territory/${which}`, { config }),
  risk: (config: Partial) => post<Grid & { values: (number | null)[][]; provenance: string }>("/api/layers/risk", { config }),
  radio: (config: Partial, gateway: LatLon) => post<Grid & { pdr: (number | null)[][]; provenance: string }>("/api/layers/radio", { config, gateway }),
};

/** Start a background job and follow it; resolves with the job result. */
export function runJob<T>(path: string, body: unknown, onProgress: (share: number, p: JobProgress) => void): { promise: Promise<T>; cancel: () => void } {
  let id: string | null = null;
  let cancelled = false;
  const promise = (async () => {
    const r = await post<{ job_id: string }>(path, body);
    id = r.job_id;
    for (;;) {
      await new Promise((res) => setTimeout(res, 350));
      const j = await api.job<T>(id);
      const p = j.progress ?? {};
      if (p.total) onProgress(Math.min(1, (p.done ?? 0) / p.total), p);
      if (j.status === "done") { onProgress(1, p); return j.result as T; }
      if (j.status === "error") throw new Error(j.error ?? "job failed");
      if (j.status === "cancelled" || cancelled) throw new Error("cancelled");
    }
  })();
  return { promise, cancel: () => { cancelled = true; if (id) api.cancelJob(id); } };
}
