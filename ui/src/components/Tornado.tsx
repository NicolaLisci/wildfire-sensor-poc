import { useState } from "react";
import { runJob, type Partial as Cfg, type RobustnessResult, type TornadoResult } from "../api";
import type { LatLon } from "../geo";
import { useI18n } from "../i18n.tsx";
import { ProgressButton } from "./ProgressButton";

export const PARAM_LABEL: Record<string, string> = {
  "plume.ground_fraction": "Smoke reaching the ground",
  "sensors.pms.gain": "PM sensor gain",
  "sensors.pms.pm_threshold_ug_m3": "PM2.5 alert threshold",
  "sensors.bme.voc_threshold": "VOC proxy threshold",
  "fire.ros_ms": "Fire rate of spread",
  "radio.path_loss_exponent": "Radio path-loss exponent",
  "radio.shadowing_sigma_db": "Radio shadowing",
};

/** Which assumptions dominate the end-to-end result, and what to measure next. */
export function Tornado({ config, nodes, gateway, target, onResult }: { config: Cfg; nodes: LatLon[]; gateway: LatLon; target: number; onResult?: (kind: "tornado" | "robustness", r: unknown) => void }) {
  const { t, pct, n } = useI18n();
  const [res, setRes] = useState<TornadoResult | null>(null);
  const [rob, setRob] = useState<RobustnessResult | null>(null);
  const [busy, setBusy] = useState<"tornado" | "robustness" | null>(null);
  const [share, setShare] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const go = async (kind: "tornado" | "robustness") => {
    setBusy(kind); setShare(0); setError(null);
    try {
      const body = kind === "tornado" ? { config, nodes, gateway, scenarios: 1000 } : { config, nodes, gateway, sets: 16, scenarios: 500 };
      const r = await runJob<TornadoResult | RobustnessResult>(`/api/jobs/${kind}`, body, (s) => setShare(s)).promise;
      if (kind === "tornado") setRes(r as TornadoResult); else setRob(r as RobustnessResult);
      onResult?.(kind, r);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null); setShare(null);
    }
  };

  const maxAbs = res ? Math.max(0.01, ...res.rows.flatMap((r) => [Math.abs(r.metric_low - res.base), Math.abs(r.metric_high - res.base)])) : 1;
  const x = (v: number) => 50 + (50 * (v - (res?.base ?? 0))) / maxAbs;

  return (
    <section className="tornado">
      <h3>{t("Which assumptions matter most")}</h3>
      <p className="hint">{t("Each assumption is moved to the low and high end of its plausible range, everything else unchanged, with the same simulated fires.")}</p>
      <ProgressButton onClick={() => go("tornado")} share={busy === "tornado" ? share : null} busy={busy === "tornado"} disabled={!!busy || nodes.length === 0}>
        {busy === "tornado" ? `${t("Running analysis…")} ${Math.round((share ?? 0) * 100)}%` : t("Rank the assumptions")}
      </ProgressButton>
      {error && <p className="error">{error}</p>}
      {res && (
        <>
          <p className="tornado-caption">{t("Effect on end-to-end alerts within {m} min (base {b})", { m: target, b: pct(res.base) })}</p>
          <ul className="tornado-rows" aria-label={t("Effect of each assumption")}>
            {res.rows.map((r) => {
              const a = x(Math.min(r.metric_low, r.metric_high)), b = x(Math.max(r.metric_low, r.metric_high));
              return (
                <li key={r.parameter}>
                  <span className="t-label">{t(PARAM_LABEL[r.parameter] ?? r.parameter)}</span>
                  <span className="t-track" title={`${n(r.low, 3)} → ${pct(r.metric_low)}, ${n(r.high, 3)} → ${pct(r.metric_high)}`}>
                    <span className="t-base" />
                    <span className="t-bar" style={{ left: `${a}%`, width: `${Math.max(0.6, b - a)}%` }} />
                  </span>
                  <span className="t-value">{r.effect >= 0 ? "+" : "−"}{n(Math.abs(r.effect) * 100, 1)} pp</span>
                </li>
              );
            })}
          </ul>
          <h3>{t("What to measure next")}</h3>
          <ol className="priorities">
            {res.rows.filter((r) => r.priority !== "LOW").concat(res.rows.filter((r) => r.priority === "LOW")).map((r) => (
              <li key={r.parameter}>
                <span className={`prio prio-${r.priority}`}>{t(r.priority)}</span>
                <strong>{t(PARAM_LABEL[r.parameter] ?? r.parameter)}</strong> <span className="muted">({t(r.provenance)})</span>
                <div className="hint">{t(r.experiment)}</div>
              </li>
            ))}
          </ol>
        </>
      )}
      <h3>{t("How robust is the result")}</h3>
      <p className="hint">{t("Draws 16 combinations of the uncertain assumptions within their ranges and simulates each one.")}</p>
      <ProgressButton onClick={() => go("robustness")} share={busy === "robustness" ? share : null} busy={busy === "robustness"} disabled={!!busy || nodes.length === 0} className="secondary-look">
        {busy === "robustness" ? `${t("Running analysis…")} ${Math.round((share ?? 0) * 100)}%` : t("Check robustness")}
      </ProgressButton>
      {rob && (
        <div className="robust">
          <p><strong>{pct(rob.median)}</strong> {t("median end-to-end alerts within {m} min", { m: target })}</p>
          <p>{t("Plausible range across assumptions: {a} – {b} (10th–90th percentile)", { a: pct(rob.p10), b: pct(rob.p90) })}</p>
          <div className="robust-strip" aria-hidden="true">
            {rob.samples.map((s, i) => <span key={i} style={{ left: `${s.metric * 100}%` }} />)}
            <b style={{ left: `${rob.p10 * 100}%`, width: `${(rob.p90 - rob.p10) * 100}%` }} />
          </div>
          <div className="ramp-ticks"><span>0%</span><span>50%</span><span>100%</span></div>
        </div>
      )}
    </section>
  );
}
