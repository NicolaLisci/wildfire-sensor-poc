import type { MCResponse } from "../api";
import { LineChart } from "./LineChart";

const pct = (v: number | null | undefined) => (v === null || v === undefined ? "–" : `${(v * 100).toFixed(1)}%`);
const min = (v: number | null | undefined) => (v === null || v === undefined ? "–" : `${v.toFixed(1)} min`);
const eur = (v: number | null | undefined) => (v === null || v === undefined ? "–" : `€${Math.round(v).toLocaleString("en")}`);

export function ResultsPanel({ run, error }: { run: MCResponse | null; error: string | null }) {
  if (error) return <section className="results empty"><p className="error">Simulation failed: {error}</p></section>;
  if (!run) {
    return (
      <section className="results empty">
        <p>Place sensors, set the wind, then run the simulation. Results appear here with a heatmap on the map.</p>
      </section>
    );
  }
  const r = run.results;
  const m = r.metrics;
  const target = String(Math.round(m.target_minutes));
  const edges = r.latency_hist.edges_min;
  let cum = 0;
  const curve = [{ x: 0, y: 0 }].concat(
    r.latency_hist.counts.map((c, i) => {
      cum += c;
      return { x: edges[i + 1], y: cum / m.n_scenarios };
    }),
  );
  const tiles: [string, string, string?][] = [
    [`Detected within ${target} min`, pct(m.p_within[target]), "primary"],
    ["Within 20 min", pct(m.p_within["20"])],
    ["Within 30 min", pct(m.p_within["30"])],
    ["Detected at all (60 min)", pct(m.p_detection)],
    ["Median time to alert", min(m.median_min)],
    ["90th percentile", min(m.p90_min)],
    ["Alert reaches gateway", pct(m.p_alert)],
    ["Sensors", String(m.n_nodes)],
    ["Cost per km²", eur(r.cost.per_km2)],
    ["Total cost", eur(r.cost.total)],
  ];
  const top = r.node_contribution
    .map((c, i) => ({ i, c }))
    .sort((a, b) => b.c - a.c)
    .slice(0, 5)
    .filter((x) => x.c > 0);
  return (
    <section className="results">
      <div className="tiles">
        {tiles.map(([label, value, kind]) => (
          <div key={label} className={`tile ${kind ?? ""}`}>
            <span className="value">{value}</span>
            <span className="label">{label}</span>
          </div>
        ))}
      </div>
      <div className="results-detail">
        <LineChart
          title={`Share of ${m.n_scenarios.toLocaleString("en")} simulated fires detected, by time since ignition`}
          points={curve}
          xLabel="minutes"
          yLabel="detected"
          xFormat={(x) => `${x}`}
          marker={{ x: m.target_minutes, label: `target ${target} min` }}
          step
        />
        <div className="side-notes">
          <p><strong>{r.coverage_gaps.length}</strong> heatmap cells below 50% detection within {target} min (gaps layer).</p>
          {top.length > 0 && (
            <p>
              First to detect most often:{" "}
              {top.map((x, k) => <span key={x.i}>{k > 0 && ", "}sensor {x.i + 1} ({Math.round(x.c * 100)}%)</span>)}.
            </p>
          )}
          <p>Protected area {r.cost.protected_km2.toFixed(2)} km², {eur(r.cost.per_protected_ha)} per protected hectare.</p>
          {run.run_id && (
            <p>
              Saved as run <a href={`/api/runs/${run.run_id}`} target="_blank" rel="noreferrer" download={`${run.run_id}.json`}>{run.run_id}</a> with config, seed and model version.
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
