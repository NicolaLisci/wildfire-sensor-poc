import { useState } from "react";
import { runJob, type Partial as Cfg, type SensitivityRow } from "../api";
import { ProgressButton } from "./ProgressButton";
import { Tornado } from "./Tornado";
import type { LatLon } from "../geo";
import type { Params } from "../params";
import { LineChart } from "./LineChart";
import { useI18n } from "../i18n.tsx";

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

export function Sensitivity({ params, config, nodes, gateway, onResult }: { params: Params; config: Cfg; nodes: LatLon[]; gateway: LatLon; onResult?: (kind: "tornado" | "robustness", r: unknown) => void }) {
  const { t, n, pct, eur, min } = useI18n();
  const [knob, setKnob] = useState<Knob>(KNOBS[0]);
  // text state: fields can be emptied while typing; values are parsed on run
  const [lo, setLo] = useState(String(KNOBS[0].min));
  const [hi, setHi] = useState(String(KNOBS[0].max));
  const [steps, setSteps] = useState("7");
  const [scen, setScen] = useState(1000);
  const [rows, setRows] = useState<SensitivityRow[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [share, setShare] = useState<number | null>(null);

  const pick = (k: string) => {
    const kn = KNOBS.find((x) => x.key === k)!;
    setKnob(kn);
    setLo(String(kn.min));
    setHi(String(kn.max));
    setRows(null);
  };

  const num = (v: string) => Number(v.replace(",", "."));
  const go = async () => {
    const a = num(lo), b = num(hi), k = num(steps);
    if (lo.trim() === "" || !Number.isFinite(a)) return setError(t("From: enter a number"));
    if (hi.trim() === "" || !Number.isFinite(b)) return setError(t("To: enter a number"));
    if (steps.trim() === "" || !Number.isInteger(k) || k < 2 || k > 15) return setError(t("Steps: enter a whole number between 2 and 15"));
    setBusy(true);
    setError(null);
    const vals = Array.from({ length: k }, (_, i) => a + ((b - a) * i) / (k - 1)).map((v) => (knob.key === "placement.node_count" ? Math.round(v) : +v.toPrecision(4)));
    try {
      setShare(0);
      const job = runJob<{ rows: SensitivityRow[] }>("/api/jobs/sensitivity", { config, nodes, gateway, parameter: knob.key, values: vals, scenarios: scen }, (s) => setShare(s));
      setRows((await job.promise).rows);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      setShare(null);
    }
  };

  return (
    <div className="sensitivity">
      <Tornado config={config} nodes={nodes} gateway={gateway} target={params.target} onResult={onResult} />
      <h3 className="sweep-title">{t("Sweep one assumption")}</h3>
      <p className="hint">{t("Vary one assumption, keep everything else as set in the Monte Carlo tab, and see how detection within {m} min responds.", { m: params.target })}</p>
      <label>
        <span>{t("Parameter")}</span>
        <select value={knob.key} onChange={(e) => pick(e.target.value)}>
          {KNOBS.map((k) => <option key={k.key} value={k.key}>{t(k.label)}</option>)}
        </select>
      </label>
      <div className="row">
        <label><span>{t("From value")}</span><input type="text" inputMode="decimal" value={lo} onChange={(e) => setLo(e.target.value)} /></label>
        <label><span>{t("To value")}</span><input type="text" inputMode="decimal" value={hi} onChange={(e) => setHi(e.target.value)} /></label>
        <label><span>{t("Steps")}</span><input type="text" inputMode="numeric" value={steps} onChange={(e) => setSteps(e.target.value)} /></label>
      </div>
      <label>
        <span>{t("Scenarios per step")}</span>
        <select value={scen} onChange={(e) => setScen(Number(e.target.value))}>
          {[200, 1000, 5000].map((v) => <option key={v} value={v}>{n(v)}</option>)}
        </select>
      </label>
      <p className="hint">{knob.replacesNodes ? t("Sensors are re-placed with the current placement strategy at each step.") : t("Uses the {n} sensors on the map.", { n: nodes.length })}</p>
      <ProgressButton onClick={go} share={share} busy={busy} disabled={busy || (!knob.replacesNodes && nodes.length === 0)}>{busy ? `${t("Running sweep…")} ${Math.round((share ?? 0) * 100)}%` : t("Run sweep")}</ProgressButton>
      {error && <p className="error">{error}</p>}
      {rows && (
        <>
          <LineChart
            title={t("Detected within {m} min vs {p}", { m: params.target, p: t(knob.label).toLowerCase() })}
            points={rows.map((r) => ({ x: r.value, y: r.p_within_target }))}
            xLabel={knob.unit || t(knob.label)}
            yLabel={t("detected")}
            yFormat={(y) => `${n(y * 100)}%`}
            xFormat={(x) => n(x, Math.abs(x) < 1 ? 3 : x % 1 ? 1 : 0)}
            showDots
          />
          <table className="data">
            <thead><tr><th>{t(knob.label)}</th><th>≤ {params.target} min</th><th>{t("Detected")}</th><th>{t("Median")}</th><th>{t("Sensors")}</th><th>{t("Cost")}</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.value}>
                  <td>{n(r.value, Math.abs(r.value) < 1 ? 3 : r.value % 1 ? 2 : 0)}</td>
                  <td>{pct(r.p_within_target)}</td>
                  <td>{pct(r.p_detection)}</td>
                  <td>{min(r.median_min)}</td>
                  <td>{r.n_nodes}</td>
                  <td>{eur(r.cost_total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}
