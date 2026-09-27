import type { ReactNode } from "react";
import type { FeasibilityResult, MCResponse } from "../api";
import { useI18n } from "../i18n.tsx";
import type { Params } from "../params";
import { Verdict } from "./Verdict";

interface Goal {
  target: string;
  required: string;
  budget: string;
}

interface Props {
  params: Params;
  onParams: (p: Partial<Params>) => void;
  location: ReactNode;
  goal: Goal;
  onGoal: (g: Partial<Goal>) => void;
  feasibility: FeasibilityResult | null;
  run: MCResponse | null;
  stale: boolean;
  goalError: string | null;
  optimizerEnabled: boolean;
  onDetails: () => void;
  advanced: ReactNode;
}

/** Main flow: 1 where, 2 goal, 3 result; everything else under "Advanced". */
export function DesignPanel(p: Props) {
  const { t, n, pct, eur } = useI18n();
  const m = p.run?.results.metrics;
  return (
    <div className="design">
      <section className="step">
        <h2><span className="step-n">1</span> {t("Where")}</h2>
        {p.location}
        <label>
          <span>{t("Study radius")} <output>{n(p.params.radius)} m</output></span>
          <input type="range" min={300} max={3000} step={100} value={p.params.radius} onChange={(e) => p.onParams({ radius: Number(e.target.value) })} />
        </label>
      </section>

      <section className="step">
        <h2><span className="step-n">2</span> {t("Goal")}</h2>
        <div className="row goal-row">
          <label><span>{t("Alert within (min)")}</span><input type="text" inputMode="decimal" value={p.goal.target} onChange={(e) => p.onGoal({ target: e.target.value })} /></label>
          <label><span>{t("In at least (%)")}</span><input type="text" inputMode="decimal" value={p.goal.required} onChange={(e) => p.onGoal({ required: e.target.value })} /></label>
          <label><span>{t("Budget (€)")}</span><input type="text" inputMode="decimal" value={p.goal.budget} onChange={(e) => p.onGoal({ budget: e.target.value })} /></label>
        </div>
        {p.goalError && <p className="error">{p.goalError}</p>}
        {!p.optimizerEnabled && <p className="hint">{t("Optimized placement is off on this online version because the server is too slow. Run the simulator locally to use it.")}</p>}
      </section>

      <section className="step">
        <h2><span className="step-n">3</span> {t("Result")}</h2>
        {p.feasibility && !p.stale ? (
          <Verdict res={p.feasibility} onDetails={p.run ? p.onDetails : undefined} />
        ) : m ? (
          <div className="verdict">
            {p.stale && <p className="stale">{t("Inputs changed since this run. Run again to update the numbers.")}</p>}
            <p className="verdict-main"><strong>{pct(m.p_alert_within_target)}</strong> {t("end-to-end alerts within {m} min", { m: n(m.target_minutes) })}</p>
            {m.ci95 && <p className="hint">{t("95% CI: {a} – {b}", { a: pct(m.ci95.p_alert_within_target[0]), b: pct(m.ci95.p_alert_within_target[1]) })}</p>}
            <p className="hint">{t("{n} sensors", { n: m.n_nodes })} · {eur(p.run!.results.cost.total)}</p>
            <button type="button" className="link" onClick={p.onDetails}>{t("All the details")}</button>
          </div>
        ) : (
          <p className="hint">{t("Design the network for your goal, or place sensors on the map and evaluate them.")}</p>
        )}
      </section>

      <details className="advanced-settings">
        <summary>{t("Advanced")}</summary>
        <p className="hint">{t("Sensor assumptions, wind, territory data, precision and manual placement. Real data are already on.")}</p>
        {p.advanced}
      </details>
    </div>
  );
}
