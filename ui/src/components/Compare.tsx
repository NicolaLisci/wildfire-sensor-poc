import { useState } from "react";
import { api, type CompareRow, type Partial as Cfg } from "../api";
import type { LatLon } from "../geo";
import type { Params } from "../params";

interface Saved {
  name: string;
  summary: string;
  config: Cfg;
  nodes: LatLon[];
  gateway: LatLon;
}

const PLACEMENT_LABEL: Record<string, string> = { hex: "hex", square: "square", random: "random", risk_based: "near roads", optimized: "optimized" };

export function Compare({ params, config, nodes, gateway }: { params: Params; config: Cfg; nodes: LatLon[]; gateway: LatLon }) {
  const [saved, setSaved] = useState<Saved[]>([]);
  const [rows, setRows] = useState<CompareRow[] | null>(null);
  const [scen, setScen] = useState(2000);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const add = () => {
    const name = `Configuration ${String.fromCharCode(65 + saved.length)}`;
    const summary = `${nodes.length} sensors, ${PLACEMENT_LABEL[params.placement]}, ${params.nodeType}, PM ${params.pmThreshold} µg/m³, wind ${params.windMode === "fixed" ? `${params.windSpeed} m/s from ${params.windDir}°` : "random"}`;
    setSaved((s) => [...s, { name, summary, config: structuredClone(config), nodes: [...nodes], gateway }]);
    setRows(null);
  };

  const go = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await api.compare(saved.map(({ name, config, nodes, gateway }) => ({ name, config, nodes, gateway })), scen);
      setRows(r.rows);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const best = (key: keyof CompareRow, lowIsGood = false) => {
    if (!rows?.length) return -1;
    const v = rows.map((r) => (r[key] as number | null) ?? (lowIsGood ? Infinity : -Infinity));
    return v.indexOf(lowIsGood ? Math.min(...v) : Math.max(...v));
  };

  return (
    <div className="compare">
      <p className="hint">Set up a network in the Monte Carlo tab, add it here, change it, add it again. Each configuration keeps its own sensors.</p>
      <button className="secondary" onClick={add} disabled={nodes.length === 0}>Add current configuration</button>
      <ul className="saved">
        {saved.map((s, i) => (
          <li key={s.name}>
            <strong>{s.name}</strong> {s.summary}
            <button className="link" onClick={() => { setSaved((x) => x.filter((_, k) => k !== i)); setRows(null); }} aria-label={`Remove ${s.name}`}>Remove</button>
          </li>
        ))}
      </ul>
      <label>
        <span>Scenarios per configuration</span>
        <select value={scen} onChange={(e) => setScen(Number(e.target.value))}>
          {[500, 2000, 10000].map((n) => <option key={n} value={n}>{n.toLocaleString("en")}</option>)}
        </select>
      </label>
      <button className="primary" onClick={go} disabled={busy || saved.length < 2}>{busy ? "Comparing…" : `Compare ${saved.length} configurations`}</button>
      {error && <p className="error">{error}</p>}
      {rows && (
        <table className="data compare-table">
          <thead>
            <tr><th /> {rows.map((r) => <th key={r.name}>{r.name}</th>)}</tr>
          </thead>
          <tbody>
            {([
              ["Sensors", "nodes", (r: CompareRow) => String(r.nodes), true],
              ["Total cost", "cost_total", (r: CompareRow) => `€${Math.round(r.cost_total).toLocaleString("en")}`, true],
              ["Cost per km²", "cost_per_km2", (r: CompareRow) => (r.cost_per_km2 === null ? "–" : `€${Math.round(r.cost_per_km2).toLocaleString("en")}`), true],
              ["Area covered", "coverage_share", (r: CompareRow) => `${(r.coverage_share * 100).toFixed(0)}%`, false],
              ["Detected at all", "p_detection", (r: CompareRow) => `${(r.p_detection * 100).toFixed(1)}%`, false],
              [`Within ${params.target} min`, "p_within_target", (r: CompareRow) => `${(r.p_within_target * 100).toFixed(1)}%`, false],
              ["Median time", "median_min", (r: CompareRow) => (r.median_min === null ? "–" : `${r.median_min.toFixed(1)} min`), true],
              ["90th percentile", "p90_min", (r: CompareRow) => (r.p90_min === null ? "–" : `${r.p90_min.toFixed(1)} min`), true],
              ["Alert reaches gateway", "p_alert", (r: CompareRow) => `${(r.p_alert * 100).toFixed(1)}%`, false],
              ["Mean radio delivery", "mean_pdr", (r: CompareRow) => (r.mean_pdr === null ? "–" : `${(r.mean_pdr * 100).toFixed(1)}%`), false],
            ] as [string, keyof CompareRow, (r: CompareRow) => string, boolean][]).map(([label, key, fmt, low]) => {
              const b = best(key, low);
              return (
                <tr key={label}>
                  <th scope="row">{label}</th>
                  {rows.map((r, i) => <td key={r.name} className={i === b ? "best" : ""}>{fmt(r)}</td>)}
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      {rows && <p className="hint">Bold marks the better value in each row. Every configuration is saved as its own run.</p>}
    </div>
  );
}
