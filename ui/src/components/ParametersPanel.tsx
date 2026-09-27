import type { Params, Placement } from "../params";
import { compass } from "../params";

interface Props {
  params: Params;
  onChange: (p: Partial<Params>) => void;
  onPlace: () => void;
  onRun: () => void;
  busy: string | null;
  nodeCount: number;
  showScenarios?: boolean;
  runLabel?: string;
}

const PLACEMENTS: [Placement, string][] = [
  ["hex", "Hexagonal grid"],
  ["square", "Square grid"],
  ["random", "Random"],
  ["risk_based", "Near roads and buildings"],
  ["optimized", "Optimized (greedy)"],
];

export function ParametersPanel({ params: p, onChange, onPlace, onRun, busy, nodeCount, showScenarios = true, runLabel = "Run simulation" }: Props) {
  const num = (k: keyof Params) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => onChange({ [k]: Number(e.target.value) } as Partial<Params>);
  return (
    <form className="params" onSubmit={(e) => { e.preventDefault(); onRun(); }}>
      <fieldset>
        <legend>Area and network</legend>
        <label>
          <span>Study radius <output>{p.radius} m</output></span>
          <input type="range" min={300} max={3000} step={100} value={p.radius} onChange={num("radius")} />
        </label>
        <label>
          <span>Sensor type</span>
          <select value={p.nodeType} onChange={(e) => onChange({ nodeType: e.target.value as Params["nodeType"] })}>
            <option value="fusion">PMS5003 + BME688 (fusion)</option>
            <option value="pms5003">PMS5003 only (particulate)</option>
            <option value="bme688">BME688 only (gas proxy)</option>
          </select>
        </label>
        <label>
          <span>Placement</span>
          <select value={p.placement} onChange={(e) => onChange({ placement: e.target.value as Placement })}>
            {PLACEMENTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>
        {p.placement === "optimized" ? (
          <label>
            <span>Required detection within target <output>{Math.round(p.targetProbability * 100)}%</output></span>
            <input type="range" min={0.5} max={0.99} step={0.01} value={p.targetProbability} onChange={num("targetProbability")} />
          </label>
        ) : (
          <label>
            <span>Sensors <output>{p.nodeCount}</output></span>
            <input type="range" min={1} max={100} step={1} value={p.nodeCount} onChange={num("nodeCount")} />
          </label>
        )}
        <button type="button" className="secondary" onClick={onPlace} disabled={!!busy}>
          {busy === "place" ? "Placing…" : p.placement === "optimized" ? "Find minimum layout" : `Place ${p.nodeCount} sensors`}
        </button>
        <p className="hint">{nodeCount} on the map. Click the map to add, drag to move, right-click to remove.</p>
      </fieldset>

      <fieldset>
        <legend>Wind</legend>
        <div className="segmented" role="radiogroup">
          {(["fixed", "random"] as const).map((m) => (
            <button type="button" key={m} role="radio" aria-checked={p.windMode === m} className={p.windMode === m ? "on" : ""} onClick={() => onChange({ windMode: m })}>
              {m === "fixed" ? "Fixed" : "Random each fire"}
            </button>
          ))}
        </div>
        {p.windMode === "fixed" ? (
          <>
            <label>
              <span>From <output>{p.windDir}° {compass(p.windDir)}</output></span>
              <input type="range" min={0} max={359} step={5} value={p.windDir} onChange={num("windDir")} />
            </label>
            <label>
              <span>Speed <output>{p.windSpeed} m/s</output></span>
              <input type="range" min={0} max={15} step={0.5} value={p.windSpeed} onChange={num("windSpeed")} />
            </label>
          </>
        ) : (
          <p className="hint">Direction uniform 0–360°, speed uniform 1–9 m/s (assumed; no ERA5 climatology yet).</p>
        )}
      </fieldset>

      <fieldset>
        <legend>Sensor sensitivity</legend>
        <label>
          <span>PM2.5 alert threshold <output>{p.pmThreshold} µg/m³</output></span>
          <input type="range" min={5} max={150} step={5} value={p.pmThreshold} onChange={num("pmThreshold")} />
        </label>
        <label>
          <span>VOC proxy threshold <output>{p.vocThreshold}</output></span>
          <input type="range" min={5} max={200} step={5} value={p.vocThreshold} onChange={num("vocThreshold")} />
        </label>
        <label>
          <span>PM sensor gain <output>×{p.pmGain.toFixed(2)}</output></span>
          <input type="range" min={0.25} max={2} step={0.05} value={p.pmGain} onChange={num("pmGain")} />
        </label>
        <label>
          <span>Smoke reaching the ground <output>{(p.groundFraction * 100).toFixed(1)}%</output></span>
          <input type="range" min={0.002} max={0.1} step={0.002} value={p.groundFraction} onChange={num("groundFraction")} />
        </label>
        <p className="hint">All four are assumptions until field tests. The last one dominates absolute numbers.</p>
      </fieldset>

      <fieldset>
        <legend>Simulation</legend>
        <label>
          <span>Ignitions</span>
          <select value={p.ignition} onChange={(e) => onChange({ ignition: e.target.value as Params["ignition"] })}>
            <option value="uniform">Anywhere in the area</option>
            <option value="risk_based">More likely near roads and buildings</option>
          </select>
        </label>
        <label>
          <span>Detection target <output>{p.target} min</output></span>
          <input type="range" min={2} max={30} step={1} value={p.target} onChange={num("target")} />
        </label>
        {showScenarios && (
          <label>
            <span>Scenarios</span>
            <select value={p.scenarios} onChange={num("scenarios")}>
              {[100, 1000, 10000, 100000].map((n) => <option key={n} value={n}>{n.toLocaleString("en")}</option>)}
            </select>
          </label>
        )}
      </fieldset>
      <button type="submit" className="primary" disabled={!!busy || nodeCount === 0}>
        {busy === "run" ? "Running…" : runLabel}
      </button>
    </form>
  );
}
