import type { Params, Placement } from "../params";
import { compass } from "../params";
import { useI18n } from "../i18n.tsx";

interface Props {
  params: Params;
  onChange: (p: Partial<Params>) => void;
  onPlace: () => void;
  onRun: () => void;
  busy: string | null;
  nodeCount: number;
  showScenarios?: boolean;
  maxScenarios?: number;
}

const PLACEMENTS: Placement[] = ["hex", "square", "random", "risk_based", "optimized"];
const PLACEMENT_LABEL: Record<Placement, string> = { hex: "Hexagonal grid", square: "Square grid", random: "Random", risk_based: "Near roads and buildings", optimized: "Optimized (greedy)" };

export function ParametersPanel({ params: p, onChange, onPlace, onRun, busy, nodeCount, showScenarios = true, maxScenarios = 100_000 }: Props) {
  const { t, n } = useI18n();
  const num = (k: keyof Params) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => onChange({ [k]: Number(e.target.value) } as Partial<Params>);
  return (
    <form id="params-form" className="params" onSubmit={(e) => { e.preventDefault(); onRun(); }}>
      <fieldset>
        <legend>{t("Area and network")}</legend>
        <label>
          <span>{t("Study radius")} <output>{n(p.radius)} m</output></span>
          <input type="range" min={300} max={3000} step={100} value={p.radius} onChange={num("radius")} />
        </label>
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
            {PLACEMENTS.map((v) => <option key={v} value={v}>{t(PLACEMENT_LABEL[v])}</option>)}
          </select>
        </label>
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
        <button type="button" className="secondary" onClick={onPlace} disabled={!!busy}>
          {busy === "place" ? t("Placing…") : p.placement === "optimized" ? t("Find minimum layout") : t("Place {n} sensors", { n: p.nodeCount })}
        </button>
        <p className="hint">{t("{n} on the map. Click the map to add, drag to move, right-click to remove.", { n: nodeCount })}</p>
      </fieldset>

      <fieldset>
        <legend>{t("Wind")}</legend>
        <div className="segmented" role="radiogroup">
          {(["fixed", "random"] as const).map((m) => (
            <button type="button" key={m} role="radio" aria-checked={p.windMode === m} className={p.windMode === m ? "on" : ""} onClick={() => onChange({ windMode: m })}>
              {m === "fixed" ? t("Fixed") : t("Random each fire")}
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
        ) : (
          <p className="hint">{t("Direction uniform 0–360°, speed uniform 1–9 m/s (assumed; no ERA5 climatology yet).")}</p>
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
        <label>
          <span>{t("Detection target")} <output>{p.target} min</output></span>
          <input type="range" min={2} max={30} step={1} value={p.target} onChange={num("target")} />
        </label>
        {showScenarios && (
          <label>
            <span>{t("Scenarios")}</span>
            <select value={p.scenarios} onChange={num("scenarios")}>
              {[100, 1000, 10000, 100000].filter((v) => v <= maxScenarios).map((v) => <option key={v} value={v}>{n(v)}</option>)}
            </select>
          </label>
        )}
      </fieldset>
    </form>
  );
}

export function RunButton({ busy, nodeCount, label }: { busy: string | null; nodeCount: number; label?: string }) {
  const { t } = useI18n();
  return (
    <button type="submit" form="params-form" className="primary" disabled={!!busy || nodeCount === 0}>
      {busy === "run" ? t("Running…") : label ?? t("Run simulation")}
    </button>
  );
}
