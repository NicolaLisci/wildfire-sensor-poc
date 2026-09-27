import { useEffect, useRef } from "react";
import type { FailureCause, MCResponse } from "../api";
import { useI18n } from "../i18n.tsx";
import { LineChart } from "./LineChart";

export const CAUSE_LABEL: Record<FailureCause, string> = { no_detection: "No sensor reached the threshold", late: "Detected after the target", radio: "Alert not delivered by radio" };
export const CAUSE_COLOR: Record<FailureCause, string> = { no_detection: "#3b4a8c", late: "#d99a1e", radio: "#8a4fb3" };
export const RISK_LABEL: Record<string, string> = {
  sensor_not_calibrated: "Sensor response is not field-calibrated",
  ground_fraction_assumed: "Share of smoke reaching the ground is an assumption and weighs heavily",
  weather_not_local: "Wind and weather are generic distributions, not local climatology (ERA5)",
  single_weather: "Only one wind condition is simulated",
  radio_flat_terrain: "Radio model ignores terrain",
  vegetation_uniform: "Vegetation is uniform: land cover and fuel types are not used",
  background_assumed: "PM2.5 background is an assumption, not the local air",
};

const pm = (lo: number, hi: number) => (hi - lo) / 2;

/** Small card on the map: the end-to-end outcome and a way to open the details. */
export function ResultsSummary({ run, error, running, share = null, stale, onOpen }: { run: MCResponse | null; error: string | null; running: boolean; share?: number | null; stale: boolean; onOpen: () => void }) {
  const { t, pct, n } = useI18n();
  if (running) {
    const v = share === null ? null : Math.round(share * 100);
    return (
      <div className="results-chip running" role="status" aria-live="polite">
        <span className="chip-main">{t("Running…")} {v !== null && <strong>{v}%</strong>}</span>
        <span className="chip-bar" aria-hidden="true"><span style={{ width: `${v ?? 0}%` }} /></span>
      </div>
    );
  }
  if (error) return <div className="results-chip error-chip" role="alert"><span>{t("Simulation failed: {e}", { e: error })}</span></div>;
  if (!run) return null;
  const m = run.results.metrics;
  const target = String(Math.round(m.target_minutes));
  const ci = m.ci95?.p_alert_within_target;
  return (
    <div className="results-chip" role="status">
      <span className="chip-main"><strong>{pct(m.p_alert_within_target)}</strong> {t("end-to-end alerts within {m} min", { m: target })}</span>
      {ci && <span className="chip-sub">± {n(pm(ci[0], ci[1]) * 100, 1)} pp</span>}
      {stale && <span className="chip-stale">{t("inputs changed")}</span>}
      <button className="primary" onClick={onOpen}>{t("Details")}</button>
    </div>
  );
}

function Bar({ value, color = "var(--action)" }: { value: number; color?: string }) {
  return <span className="hbar" aria-hidden="true"><span style={{ width: `${Math.max(0, Math.min(1, value)) * 100}%`, background: color }} /></span>;
}

/** On-demand drawer: decision summary first, advanced metrics after. */
export function ResultsDrawer({ run, stale, onClose }: { run: MCResponse; stale: boolean; onClose: () => void }) {
  const { t, n, pct, eur, min } = useI18n();
  const closeBtn = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    closeBtn.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const r = run.results;
  const m = r.metrics;
  const target = String(Math.round(m.target_minutes));
  const ci = m.ci95;
  const edges = r.latency_hist.edges_min;
  let cum = 0;
  const curve = [{ x: 0, y: 0 }].concat(r.latency_hist.counts.map((c, i) => { cum += c; return { x: edges[i + 1], y: cum / m.n_scenarios }; }));
  const tiles: [string, string][] = [
    [t("Detected at all (60 min)"), pct(m.p_detection)],
    [t("Within {m} min", { m: 20 }), pct(m.p_within["20"])],
    [t("Within {m} min", { m: 30 }), pct(m.p_within["30"])],
    [t("Median time to alert"), min(m.median_min)],
    [t("90th percentile"), min(m.p90_min)],
    [t("Alert reaches gateway"), pct(m.p_alert)],
    [t("Cost per km²"), eur(r.cost.per_km2)],
  ];
  const top = r.node_contribution.map((c, i) => ({ i, c })).sort((a, b) => b.c - a.c).slice(0, 5).filter((x) => x.c > 0);
  const f = r.failures;
  const fn = r.funnel;
  const causes: FailureCause[] = ["no_detection", "late", "radio"];

  return (
    <section className="results-drawer" role="dialog" aria-label={t("Simulation results")}>
      <div className="drawer-head">
        <h2>{t("Simulation results")}</h2>
        <button ref={closeBtn} className="icon-btn" onClick={onClose} aria-label={t("Close")}>×</button>
      </div>
      {stale && <p className="stale">{t("Inputs changed since this run. Run again to update the numbers.")}</p>}

      <div className="decision">
        <div className="outcome">
          <span className="outcome-value">{pct(m.p_alert_within_target)}</span>
          <span className="outcome-label">{t("end-to-end alerts within {m} min", { m: target })}</span>
          {ci && <span className="outcome-ci">{t("95% CI: {a} – {b}", { a: pct(ci.p_alert_within_target[0]), b: pct(ci.p_alert_within_target[1]) })}</span>}
          <span className="outcome-meta">
            {m.adaptive
              ? t("{n} simulated fires, stopped at ± {h} pp ({r})", { n: n(m.n_scenarios), h: n(m.adaptive.achieved_half_width * 100, 1), r: t(m.adaptive.reason) })
              : t("{n} simulated fires", { n: n(m.n_scenarios) })}
          </span>
        </div>
        <div className="network-box">
          <h3>{t("Network")}</h3>
          <p><strong>{m.n_nodes}</strong> {t("sensors")} · <strong>1</strong> {t("gateway")}</p>
          <p><strong>{eur(r.cost.total)}</strong> {t("estimated cost")}</p>
        </div>
        {fn && (
          <div className="funnel">
            <h3>{t("From detection to alert")}</h3>
            <div className="funnel-row"><span>{t("Detection within {m} min", { m: target })}</span><Bar value={fn.detection_within_target} /><strong>{pct(fn.detection_within_target)}</strong></div>
            <div className="funnel-row"><span>{t("Radio delivery, when detected")}</span><Bar value={fn.delivery_given_detection ?? 0} /><strong>{fn.delivery_given_detection === null ? "–" : pct(fn.delivery_given_detection)}</strong></div>
            <div className="funnel-row total"><span>{t("End-to-end alert")}</span><Bar value={fn.end_to_end} /><strong>{pct(fn.end_to_end)}</strong></div>
          </div>
        )}
        {f && f.total > 0.0005 && (
          <div className="failures">
            <h3>{t("Why fires were missed ({p} of all)", { p: pct(f.total) })}</h3>
            {causes.map((c) => (
              <div key={c} className="funnel-row"><span><i className="dot-key" style={{ background: CAUSE_COLOR[c] }} /> {t(CAUSE_LABEL[c])}</span><Bar value={f.of_failures[c]} color={CAUSE_COLOR[c]} /><strong>{pct(f.of_failures[c], 0)}</strong></div>
            ))}
          </div>
        )}
        {r.background && (
          <div className="false-alarms">
            <h3>{t("False alarms from the background air")}</h3>
            <p><strong>{pct(r.background.share_hours_over_alert, 1)}</strong> {t("of fire-season hours: background PM2.5 alone would exceed the alert threshold on every sensor (about {h} hours per season).", { h: n(Math.round(r.background.hours_per_season_over_alert)) })}</p>
            <p className="hint">{t("CAMS {a}–{b}: median {m} µg/m³, 99th percentile {p} µg/m³, grid point {d} km away (regional air, ~80 km cells).", { a: r.background.period[0].slice(0, 4), b: r.background.period[1].slice(0, 4), m: n(r.background.median, 1), p: n(r.background.p99, 0), d: n(r.background.distance_km, 0) })}</p>
          </div>
        )}
        {r.risks && r.risks.length > 0 && (
          <div className="risks">
            <h3>{t("Main risks to this conclusion")}</h3>
            <ul>{r.risks.map((x) => <li key={x.key}>{t(RISK_LABEL[x.key] ?? x.key)}</li>)}</ul>
          </div>
        )}
      </div>

      <details className="advanced">
        <summary>{t("All metrics")}</summary>
        <div className="tiles">
          {tiles.map(([label, value]) => (
            <div key={label} className="tile"><span className="value">{value}</span><span className="label">{label}</span></div>
          ))}
        </div>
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
          {top.length > 0 && <p>{t("First to detect most often:")} {top.map((x, k) => <span key={x.i}>{k > 0 && ", "}{t("sensor {i}", { i: x.i + 1 })} ({Math.round(x.c * 100)}%)</span>)}.</p>}
          <p>{t("Protected area {a} km², {c} per protected hectare.", { a: n(r.cost.protected_km2, 2), c: eur(r.cost.per_protected_ha) })}</p>
        </div>
      </details>
      {run.run_id && (
        <p className="run-link">{t("Saved as run")} <a href={`/api/runs/${run.run_id}`} target="_blank" rel="noreferrer" download={`${run.run_id}.json`}>{run.run_id}</a> {t("with config, seed and model version.")}</p>
      )}
    </section>
  );
}
