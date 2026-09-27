import type { MCResponse } from "../api";
import { LineChart } from "./LineChart";
import { useI18n } from "../i18n.tsx";

export function ResultsPanel({ run, error }: { run: MCResponse | null; error: string | null }) {
  const { t, n, pct, eur, min } = useI18n();
  if (error) return <section className="results empty"><p className="error">{t("Simulation failed: {e}", { e: error })}</p></section>;
  if (!run) {
    return (
      <section className="results empty">
        <p>{t("Place sensors, set the wind, then run the simulation. Results appear here with a heatmap on the map.")}</p>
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
    [t("Detected within {m} min", { m: target }), pct(m.p_within[target]), "primary"],
    [t("Within {m} min", { m: 20 }), pct(m.p_within["20"])],
    [t("Within {m} min", { m: 30 }), pct(m.p_within["30"])],
    [t("Detected at all (60 min)"), pct(m.p_detection)],
    [t("Median time to alert"), min(m.median_min)],
    [t("90th percentile"), min(m.p90_min)],
    [t("Alert reaches gateway"), pct(m.p_alert)],
    [t("Sensors"), String(m.n_nodes)],
    [t("Cost per km²"), eur(r.cost.per_km2)],
    [t("Total cost"), eur(r.cost.total)],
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
          title={t("Share of {n} simulated fires detected, by time since ignition", { n: n(m.n_scenarios) })}
          points={curve}
          xLabel={t("minutes")}
          yLabel={t("detected")}
          yFormat={(y) => `${n(y * 100)}%`}
          xFormat={(x) => `${x}`}
          marker={{ x: m.target_minutes, label: t("target {m} min", { m: target }) }}
          step
        />
        <div className="side-notes">
          <p>{t("{n} heatmap cells below 50% detection within {m} min (gaps layer).", { n: r.coverage_gaps.length, m: target })}</p>
          {top.length > 0 && (
            <p>
              {t("First to detect most often:")}{" "}
              {top.map((x, k) => <span key={x.i}>{k > 0 && ", "}{t("sensor {i}", { i: x.i + 1 })} ({Math.round(x.c * 100)}%)</span>)}.
            </p>
          )}
          <p>{t("Protected area {a} km², {c} per protected hectare.", { a: n(r.cost.protected_km2, 2), c: eur(r.cost.per_protected_ha) })}</p>
          {run.run_id && (
            <p>
              {t("Saved as run")} <a href={`/api/runs/${run.run_id}`} target="_blank" rel="noreferrer" download={`${run.run_id}.json`}>{run.run_id}</a> {t("with config, seed and model version.")}
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
