import { useState } from "react";
import { runJob, type CompareRow, type Partial as Cfg } from "../api";
import { ProgressButton } from "./ProgressButton";
import type { LatLon } from "../geo";
import type { Params } from "../params";
import { useI18n } from "../i18n.tsx";

interface Saved {
  name: string;
  summary: string;
  config: Cfg;
  nodes: LatLon[];
  gateway: LatLon;
}

const PLACEMENT_LABEL: Record<string, string> = { hex: "Hexagonal grid", square: "Square grid", random: "Random", risk_based: "Near roads and buildings", optimized: "Optimized (greedy)" };

export function Compare({ params, config, nodes, gateway }: { params: Params; config: Cfg; nodes: LatLon[]; gateway: LatLon }) {
  const { t, n, pct, eur, min } = useI18n();
  const [saved, setSaved] = useState<Saved[]>([]);
  const [rows, setRows] = useState<CompareRow[] | null>(null);
  const [scen, setScen] = useState(2000);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [share, setShare] = useState<number | null>(null);

  const add = () => {
    const name = t("Configuration {l}", { l: String.fromCharCode(65 + saved.length) });
    const wind = params.windMode === "fixed" ? t("wind {s} m/s from {d}°", { s: n(params.windSpeed, 1), d: params.windDir }) : t("random wind");
    const summary = `${t("{n} sensors", { n: nodes.length })}, ${t(PLACEMENT_LABEL[params.placement]).toLowerCase()}, ${params.nodeType}, PM ${params.pmThreshold} µg/m³, ${wind}`;
    setSaved((s) => [...s, { name, summary, config: structuredClone(config), nodes: [...nodes], gateway }]);
    setRows(null);
  };

  const go = async () => {
    setBusy(true);
    setError(null);
    try {
      setShare(0);
      const job = runJob<{ rows: CompareRow[] }>("/api/jobs/compare", { configs: saved.map(({ name, config, nodes, gateway }) => ({ name, config, nodes, gateway })), scenarios: scen }, (s) => setShare(s));
      setRows((await job.promise).rows);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      setShare(null);
    }
  };

  const best = (key: keyof CompareRow, lowIsGood = false) => {
    if (!rows?.length) return -1;
    const v = rows.map((r) => (r[key] as number | null) ?? (lowIsGood ? Infinity : -Infinity));
    return v.indexOf(lowIsGood ? Math.min(...v) : Math.max(...v));
  };

  return (
    <div className="compare">
      <p className="hint">{t("Set up a network in the Monte Carlo tab, add it here, change it, add it again. Each configuration keeps its own sensors.")}</p>
      <button className="secondary" onClick={add} disabled={nodes.length === 0}>{t("Add current configuration")}</button>
      <ul className="saved">
        {saved.map((s, i) => (
          <li key={s.name}>
            <strong>{s.name}</strong> {s.summary}
            <button className="link" onClick={() => { setSaved((x) => x.filter((_, k) => k !== i)); setRows(null); }} aria-label={t("Remove {name}", { name: s.name })}>{t("Remove")}</button>
          </li>
        ))}
      </ul>
      <label>
        <span>{t("Scenarios per configuration")}</span>
        <select value={scen} onChange={(e) => setScen(Number(e.target.value))}>
          {[500, 2000, 10000].map((v) => <option key={v} value={v}>{n(v)}</option>)}
        </select>
      </label>
      <ProgressButton onClick={go} share={share} busy={busy} disabled={busy || saved.length < 2}>{busy ? `${t("Comparing…")} ${Math.round((share ?? 0) * 100)}%` : t("Compare {n} configurations", { n: saved.length })}</ProgressButton>
      {error && <p className="error">{error}</p>}
      {rows && (
        <table className="data compare-table">
          <thead>
            <tr><th /> {rows.map((r) => <th key={r.name}>{r.name}</th>)}</tr>
          </thead>
          <tbody>
            {([
              [t("Sensors"), "nodes", (r: CompareRow) => String(r.nodes), true],
              [t("Total cost"), "cost_total", (r: CompareRow) => eur(r.cost_total), true],
              [t("Cost per km²"), "cost_per_km2", (r: CompareRow) => eur(r.cost_per_km2), true],
              [t("Area covered"), "coverage_share", (r: CompareRow) => pct(r.coverage_share, 0), false],
              [t("Detected at all"), "p_detection", (r: CompareRow) => pct(r.p_detection), false],
              [t("Within {m} min", { m: params.target }), "p_within_target", (r: CompareRow) => pct(r.p_within_target), false],
              [t("Median time"), "median_min", (r: CompareRow) => min(r.median_min), true],
              [t("90th percentile"), "p90_min", (r: CompareRow) => min(r.p90_min), true],
              [t("Alert reaches gateway"), "p_alert", (r: CompareRow) => pct(r.p_alert), false],
              [t("Mean radio delivery"), "mean_pdr", (r: CompareRow) => pct(r.mean_pdr), false],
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
      {rows && <p className="hint">{t("Bold marks the better value in each row. Every configuration is saved as its own run.")}</p>}
    </div>
  );
}
