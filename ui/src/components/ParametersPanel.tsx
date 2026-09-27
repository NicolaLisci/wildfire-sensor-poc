import type { Params, Placement } from "../params";
import { compass, DEFAULT_PARAMS } from "../params";
import type { Climatology, JobProgress } from "../api";
import { ProgressButton } from "./ProgressButton";
import { useI18n } from "../i18n.tsx";

interface Props {
  params: Params;
  onChange: (p: Partial<Params>) => void;
  onPlace: () => void;
  onRun: () => void;
  busy: string | null;
  nodeCount: number;
  showScenarios?: boolean;
  touch?: boolean;
  compact?: boolean;
  maxScenarios?: number;
  optimizerEnabled?: boolean;
  climatology?: Climatology | null;
  canFetchClimate?: boolean;
  climateJob?: { elapsed: number } | null;
  climateError?: string | null;
  job?: { progress: JobProgress | null; started: number } | null;
  onCancelJob?: () => void;
}

const PLACEMENTS: Placement[] = ["hex", "square", "random", "risk_based", "optimized"];
const PLACEMENT_LABEL: Record<Placement, string> = { hex: "Hexagonal grid", square: "Square grid", random: "Random", risk_based: "Near roads and buildings", optimized: "Optimized (greedy)" };

/** Overall share of the optimiser job: training 0-45%, validation 45-90%, greedy adding 90-100%. */
export function jobShare(p: JobProgress | null, target: number): number {
  if (!p?.phase) return 0;
  const f = (p.done ?? 0) / Math.max(p.total ?? 1, 1);
  if (p.phase === "training") return 0.45 * f;
  if (p.phase === "validation") return 0.45 + 0.45 * f;
  return 0.9 + 0.1 * Math.min(1, (p.p_validation ?? 0) / Math.max(target, 1e-9));
}

const SENSITIVITY_KEYS = ["pmThreshold", "vocThreshold", "pmGain", "groundFraction"] as const;

export function ParametersPanel({ compact = false, touch = false, params: p, onChange, onPlace, onRun, busy, nodeCount, showScenarios = true, maxScenarios = 100_000, optimizerEnabled = true, job, onCancelJob, climatology = null, canFetchClimate = false, climateJob = null, climateError = null }: Props) {
  const { t, n, pct } = useI18n();
  const share = job ? jobShare(job.progress, p.targetProbability) : 0;
  const elapsed = job ? (Date.now() - job.started) / 1000 : 0;
  const eta = job && share > 0.05 ? Math.max(0, Math.round((elapsed * (1 - share)) / share)) : null;
  const sensitivityIsDefault = SENSITIVITY_KEYS.every((k) => p[k] === DEFAULT_PARAMS[k]);
  const jp = job?.progress;
  const statusText = !job ? "" : !jp?.phase ? t("Waiting for a free slot…")
    : jp.phase === "adding" ? t("{n} sensors placed, {p} of validation fires detected in time", { n: jp.n ?? 0, p: pct(jp.p_validation ?? 0) })
    : t(jp.phase === "training" ? "Scoring candidate positions on training fires: {d} of {n}" : "Scoring candidate positions on validation fires: {d} of {n}", { d: jp.done ?? 0, n: jp.total ?? 0 });
  const num = (k: keyof Params) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => onChange({ [k]: Number(e.target.value) } as Partial<Params>);
  return (
    <form id="params-form" className="params" onSubmit={(e) => { e.preventDefault(); onRun(); }}>
      <fieldset>
        <legend>{t(compact ? "Sensors on the map" : "Area and network")}</legend>
        {!compact && (
          <label>
            <span>{t("Study radius")} <output>{n(p.radius)} m</output></span>
            <input type="range" min={300} max={3000} step={100} value={p.radius} onChange={num("radius")} />
          </label>
        )}
        <label>
          <span>{t("Sensor type")}</span>
          <select value={p.nodeType} onChange={(e) => onChange({ nodeType: e.target.value as Params["nodeType"] })}>
            <option value="fusion">{t("PMS5003 + BME688 (fusion)")}</option>
            <option value="pms5003">{t("PMS5003 only (particulate)")}</option>
            <option value="bme688">{t("BME688 only (gas proxy)")}</option>
          </select>
        </label>
        <label>
          <span>{t("Placement")}</span>
          <select value={p.placement} onChange={(e) => onChange({ placement: e.target.value as Placement })}>
            {PLACEMENTS.filter((v) => optimizerEnabled || v !== "optimized").map((v) => <option key={v} value={v}>{t(PLACEMENT_LABEL[v])}</option>)}
          </select>
        </label>
        {!optimizerEnabled && <p className="hint">{t("Optimized placement is off on this online version because the server is too slow. Run the simulator locally to use it.")}</p>}
        {p.placement === "optimized" ? (
          <label>
            <span>{t("Required detection within target")} <output>{Math.round(p.targetProbability * 100)}%</output></span>
            <input type="range" min={0.5} max={0.99} step={0.01} value={p.targetProbability} onChange={num("targetProbability")} />
          </label>
        ) : (
          <label>
            <span>{t("Sensors")} <output>{p.nodeCount}</output></span>
            <input type="range" min={1} max={100} step={1} value={p.nodeCount} onChange={num("nodeCount")} />
          </label>
        )}
        <button
          type="button"
          className={`secondary place-button${job ? " working" : ""}`}
          onClick={onPlace}
          disabled={!!busy}
          style={job ? { backgroundImage: `linear-gradient(90deg, rgba(31,111,92,0.18) ${Math.round(share * 100)}%, transparent ${Math.round(share * 100)}%)` } : undefined}
          aria-valuenow={job ? Math.round(share * 100) : undefined}
        >
          {job ? `${t("Placing…")} ${Math.round(share * 100)}%` : busy === "place" ? t("Placing…") : p.placement === "optimized" ? t("Find minimum layout") : t("Place {n} sensors", { n: p.nodeCount })}
        </button>
        {job && (
          <p className="place-status" role="status" aria-live="polite">
            {statusText}{eta !== null && <> · {t("about {s} s left", { s: eta })}</>}{" "}
            <button type="button" className="link" onClick={onCancelJob}>{t("Cancel")}</button>
          </p>
        )}
        <p className="hint">{t(touch ? "{n} on the map. Tap the map to add one, drag to move, tap a sensor to remove it." : "{n} on the map. Click the map to add, drag to move, right-click or click a sensor to remove it.", { n: nodeCount })}</p>
      </fieldset>

      <fieldset>
        <legend>{t("Wind")}</legend>
        <div className={`segmented${climatology || canFetchClimate ? " three" : ""}`} role="radiogroup">
          {((climatology || canFetchClimate ? ["fixed", "random", "era5"] : ["fixed", "random"]) as Params["windMode"][]).map((m) => (
            <button type="button" key={m} role="radio" aria-checked={p.windMode === m} className={p.windMode === m ? "on" : ""} onClick={() => onChange({ windMode: m })}>
              {m === "fixed" ? t("Fixed") : m === "era5" ? t("Local climate") : t("Random each fire")}
            </button>
          ))}
        </div>
        {p.windMode === "fixed" ? (
          <>
            <label>
              <span>{t("From")} <output>{p.windDir}° {t(compass(p.windDir))}</output></span>
              <input type="range" min={0} max={359} step={5} value={p.windDir} onChange={num("windDir")} />
            </label>
            <label>
              <span>{t("Speed")} <output>{n(p.windSpeed, 1)} m/s</output></span>
              <input type="range" min={0} max={15} step={0.5} value={p.windSpeed} onChange={num("windSpeed")} />
            </label>
          </>
        ) : p.windMode === "era5" && climateJob ? (
          <p className="hint climate-status" role="status">{t("Downloading the local climate from Copernicus… {s} s (usually about a minute, once per area)", { s: climateJob.elapsed })}</p>
        ) : p.windMode === "era5" && climateError ? (
          <p className="error">{t("Local climate unavailable: {e}", { e: climateError })}</p>
        ) : p.windMode === "era5" && climatology ? (
          <p className="hint">{t("Each fire takes a real hour from ERA5-Land {a}–{b} at {lat}°N {lon}°E ({d} km away): June–September, 10:00–20:00 UTC. Wind, temperature and humidity stay consistent.", { a: climatology.period[0].slice(0, 4), b: climatology.period[1].slice(0, 4), lat: n(climatology.grid_lat, 2), lon: n(climatology.grid_lon, 2), d: n(climatology.distance_km, 1) })}</p>
        ) : (
          <p className="hint">{climatology ? t("Direction uniform 0–360°, speed uniform 1–9 m/s (assumed).") : t("Direction uniform 0–360°, speed uniform 1–9 m/s (assumed; no ERA5 climatology yet).")}</p>
        )}
      </fieldset>

      <fieldset>
        <legend>{t("Sensor sensitivity")}</legend>
        <label>
          <span>{t("PM2.5 alert threshold")} <output>{p.pmThreshold} µg/m³</output></span>
          <input type="range" min={5} max={150} step={5} value={p.pmThreshold} onChange={num("pmThreshold")} />
        </label>
        <label>
          <span>{t("VOC proxy threshold")} <output>{p.vocThreshold}</output></span>
          <input type="range" min={5} max={200} step={5} value={p.vocThreshold} onChange={num("vocThreshold")} />
        </label>
        <label>
          <span>{t("PM sensor gain")} <output>×{n(p.pmGain, 2)}</output></span>
          <input type="range" min={0.25} max={2} step={0.05} value={p.pmGain} onChange={num("pmGain")} />
        </label>
        <label>
          <span>{t("Smoke reaching the ground")} <output>{n(p.groundFraction * 100, 1)}%</output></span>
          <input type="range" min={0.002} max={0.1} step={0.002} value={p.groundFraction} onChange={num("groundFraction")} />
        </label>
        <p className="hint">{t("All four are assumptions until field tests. The last one dominates absolute numbers.")}</p>
        <button type="button" className="link reset" disabled={sensitivityIsDefault} onClick={() => onChange(Object.fromEntries(SENSITIVITY_KEYS.map((k) => [k, DEFAULT_PARAMS[k]])) as Partial<Params>)}>
          {t("Reset to defaults")}
        </button>
      </fieldset>

      <fieldset className="territory">
        <legend>{t("Territory data")}</legend>
        <label className="check"><input type="checkbox" checked={p.realVegetation} onChange={(e) => onChange({ realVegetation: e.target.checked })} /> {t("Real vegetation: fire spreads by land-cover class, no fires on water or buildings")} <span className="src">ESA WorldCover 10 m</span></label>
        <label className="check"><input type="checkbox" checked={p.slopeEffect} onChange={(e) => onChange({ slopeEffect: e.target.checked })} /> {t("Slope: fires on steep ground grow faster")} <span className="src">Copernicus DEM 30 m</span></label>
        <label className="check"><input type="checkbox" checked={p.terrainRadio} onChange={(e) => onChange({ terrainRadio: e.target.checked })} /> {t("Radio with terrain: hills between sensor and gateway weaken the signal")} <span className="src">Copernicus DEM 30 m</span></label>
        <label className="check"><input type="checkbox" checked={p.fireHistory} onChange={(e) => onChange({ fireHistory: e.target.checked })} /> {t("Past fires raise the ignition risk (with ignitions near roads and buildings)")} <span className="src">EFFIS</span></label>
        <label className="check"><input type="checkbox" checked={p.camsBackground} onChange={(e) => onChange({ camsBackground: e.target.checked })} /> {t("Real PM2.5 background: sets the sensors' baseline and estimates false alarms from dust and pollution")} <span className="src">CAMS EAC4</span></label>
        <p className="hint">{t("Downloaded automatically for the chosen area the first time, then kept.")}</p>
      </fieldset>

      <fieldset>
        <legend>{t("Simulation")}</legend>
        <label>
          <span>{t("Ignitions")}</span>
          <select value={p.ignition} onChange={(e) => onChange({ ignition: e.target.value as Params["ignition"] })}>
            <option value="uniform">{t("Anywhere in the area")}</option>
            <option value="risk_based">{t("More likely near roads and buildings")}</option>
          </select>
        </label>
        {!compact && (
          <label>
            <span>{t("Detection target")} <output>{p.target} min</output></span>
            <input type="range" min={2} max={30} step={1} value={p.target} onChange={num("target")} />
          </label>
        )}
        {showScenarios && (
          <>
            <label>
              <span>{t("Precision")}</span>
              <select value={p.precision} onChange={(e) => onChange({ precision: e.target.value as Params["precision"] })}>
                <option value="fast">{t("Fast (± 5 points)")}</option>
                <option value="balanced">{t("Balanced (± 2 points)")}</option>
                <option value="high">{t("High confidence (± 1 point)")}</option>
                <option value="fixed">{t("Fixed number of fires")}</option>
              </select>
            </label>
            {p.precision === "fixed" ? (
              <label>
                <span>{t("Scenarios")}</span>
                <select value={p.scenarios} onChange={num("scenarios")}>
                  {[100, 1000, 10000, 100000].filter((v) => v <= maxScenarios).map((v) => <option key={v} value={v}>{n(v)}</option>)}
                </select>
              </label>
            ) : (
              <p className="hint">{t("Simulates more fires until the end-to-end result is known within the chosen margin, up to 20,000.")}</p>
            )}
          </>
        )}
      </fieldset>
    </form>
  );
}

export function RunButton({ busy, nodeCount, label, share = null, secondary = false }: { busy: string | null; nodeCount: number; label?: string; share?: number | null; secondary?: boolean }) {
  const { t } = useI18n();
  const running = busy === "run";
  return (
    <ProgressButton type="submit" form="params-form" share={share} busy={running} disabled={!!busy || nodeCount === 0} className={secondary ? "secondary-look" : ""}>
      {running ? `${t("Running…")}${share !== null ? ` ${Math.round(share * 100)}%` : ""}` : label ?? t("Run simulation")}
    </ProgressButton>
  );
}
