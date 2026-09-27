import { useState } from "react";
import { api, type Partial as Cfg, type SensitivityRow } from "../api";
import type { LatLon } from "../geo";
import type { Params } from "../params";
import { LineChart } from "./LineChart";

interface Knob {
  key: string;
  label: string;
  unit: string;
  min: number;
  max: number;
  replacesNodes?: boolean;
}

const KNOBS: Knob[] = [
  { key: "sensors.pms.pm_threshold_ug_m3", label: "PM2.5 alert threshold", unit: "µg/m³", min: 5, max: 150 },
  { key: "sensors.bme.voc_threshold", label: "VOC proxy threshold", unit: "", min: 5, max: 200 },
  { key: "sensors.pms.gain", label: "PM sensor gain", unit: "×", min: 0.25, max: 2 },
  { key: "plume.ground_fraction", label: "Smoke reaching the ground", unit: "", min: 0.002, max: 0.1 },
  { key: "weather.wind_speed_ms", label: "Wind speed (fixed wind)", unit: "m/s", min: 0.5, max: 12 },
  { key: "placement.node_count", label: "Number of sensors (re-placed, spacing follows)", unit: "", min: 5, max: 100, replacesNodes: true },
  { key: "radio.path_loss_exponent", label: "Radio path-loss exponent", unit: "", min: 2, max: 4 },
];

export function Sensitivity({ params, config, nodes, gateway }: { params: Params; config: Cfg; nodes: LatLon[]; gateway: LatLon }) {
  const [knob, setKnob] = useState<Knob>(KNOBS[0]);
  const [lo, setLo] = useState(KNOBS[0].min);
  const [hi, setHi] = useState(KNOBS[0].max);
  const [steps, setSteps] = useState(7);
  const [scen, setScen] = useState(1000);
  const [rows, setRows] = useState<SensitivityRow[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pick = (k: string) => {
    const kn = KNOBS.find((x) => x.key === k)!;
    setKnob(kn);
    setLo(kn.min);
    setHi(kn.max);
    setRows(null);
  };

  const go = async () => {
    setBusy(true);
    setError(null);
    const vals = Array.from({ length: steps }, (_, i) => lo + ((hi - lo) * i) / Math.max(steps - 1, 1)).map((v) => (knob.key === "placement.node_count" ? Math.round(v) : +v.toPrecision(4)));
    try {
      const r = await api.sensitivity(config, nodes, gateway, knob.key, vals, scen);
      setRows(r.rows);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="sensitivity">
      <p className="hint">Vary one assumption, keep everything else as set in the Monte Carlo tab, and see how detection within {params.target} min responds.</p>
      <label>
        <span>Parameter</span>
        <select value={knob.key} onChange={(e) => pick(e.target.value)}>
          {KNOBS.map((k) => <option key={k.key} value={k.key}>{k.label}</option>)}
        </select>
      </label>
      <div className="row">
        <label><span>From</span><input type="number" value={lo} step="any" onChange={(e) => setLo(Number(e.target.value))} /></label>
        <label><span>To</span><input type="number" value={hi} step="any" onChange={(e) => setHi(Number(e.target.value))} /></label>
        <label><span>Steps</span><input type="number" min={2} max={15} value={steps} onChange={(e) => setSteps(Number(e.target.value))} /></label>
      </div>
      <label>
        <span>Scenarios per step</span>
        <select value={scen} onChange={(e) => setScen(Number(e.target.value))}>
          {[200, 1000, 5000].map((n) => <option key={n} value={n}>{n.toLocaleString("en")}</option>)}
        </select>
      </label>
      <p className="hint">{knob.replacesNodes ? `Sensors are re-placed with the ${params.placement} strategy at each step.` : `Uses the ${nodes.length} sensors on the map.`}</p>
      <button className="primary" onClick={go} disabled={busy || (!knob.replacesNodes && nodes.length === 0)}>{busy ? "Running sweep…" : "Run sweep"}</button>
      {error && <p className="error">{error}</p>}
      {rows && (
        <>
          <LineChart
            title={`Detected within ${params.target} min vs ${knob.label.toLowerCase()}`}
            points={rows.map((r) => ({ x: r.value, y: r.p_within_target }))}
            xLabel={knob.unit || knob.label}
            yLabel="detected"
            xFormat={(x) => (Math.abs(x) < 1 ? x.toFixed(3) : x.toFixed(x % 1 ? 1 : 0))}
            showDots
          />
          <table className="data">
            <thead><tr><th>{knob.label}</th><th>≤ {params.target} min</th><th>Detected</th><th>Median</th><th>Sensors</th><th>Cost</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.value}>
                  <td>{r.value}</td>
                  <td>{(r.p_within_target * 100).toFixed(1)}%</td>
                  <td>{(r.p_detection * 100).toFixed(1)}%</td>
                  <td>{r.median_min === null ? "–" : `${r.median_min.toFixed(1)} min`}</td>
                  <td>{r.n_nodes}</td>
                  <td>€{Math.round(r.cost_total).toLocaleString("en")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}
