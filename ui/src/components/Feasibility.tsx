import { useState } from "react";
import { runJob, type FeasibilityResult, type Partial as Cfg } from "../api";
import type { LatLon } from "../geo";
import { useI18n } from "../i18n.tsx";
import type { Params } from "../params";
import { LineChart } from "./LineChart";
import { ProgressButton } from "./ProgressButton";
import { CAUSE_LABEL } from "./ResultsPanel";

/** Guided mode: target, probability and budget in, a network verdict out. */
export function Feasibility({ params, config, gateway, onApply, onResult, optimizerEnabled }: { params: Params; config: Cfg; gateway: LatLon; onApply: (nodes: LatLon[]) => void; onResult?: (r: FeasibilityResult) => void; optimizerEnabled: boolean }) {
  const { t, pct, eur, n } = useI18n();
  const [target, setTarget] = useState(String(params.target));
  const [required, setRequired] = useState("85");
  const [budget, setBudget] = useState("3000");
  const [nodeType, setNodeType] = useState(params.nodeType);
  const [res, setRes] = useState<FeasibilityResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [share, setShare] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const go = async () => {
    const tm = Number(target.replace(",", ".")), rq = Number(required.replace(",", ".")) / 100, bg = Number(budget.replace(",", "."));
    if (!(tm > 0)) return setError(t("Target: enter minutes greater than 0"));
    if (!(rq > 0 && rq < 1)) return setError(t("Required share: enter a percentage between 1 and 99"));
    if (!(bg >= 0)) return setError(t("Budget: enter an amount in euro"));
    setBusy(true); setShare(0); setError(null);
    try {
      const r = await runJob<FeasibilityResult>("/api/jobs/feasibility", { config, gateway, target_minutes: tm, required: rq, budget_eur: bg, node_type: nodeType }, (s) => setShare(s)).promise;
      setRes(r); onResult?.(r);
      if (r.network.nodes.length) onApply(r.network.nodes);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false); setShare(null);
    }
  };

  if (!optimizerEnabled) return <p className="hint">{t("Optimized placement is off on this online version because the server is too slow. Run the simulator locally to use it.")}</p>;

  const verdictText = { feasible: t("Feasible"), borderline: t("Borderline"), not_feasible: t("Not feasible") };
  return (
    <div className="feasibility">
      <p className="hint">{t("Tell the tool what the network must achieve and what it may cost. It proposes the smallest network it finds and checks it on independent simulated fires.")}</p>
      <div className="row">
        <label><span>{t("Alert within (min)")}</span><input type="text" inputMode="decimal" value={target} onChange={(e) => setTarget(e.target.value)} /></label>
        <label><span>{t("In at least (%)")}</span><input type="text" inputMode="decimal" value={required} onChange={(e) => setRequired(e.target.value)} /></label>
        <label><span>{t("Budget (€)")}</span><input type="text" inputMode="decimal" value={budget} onChange={(e) => setBudget(e.target.value)} /></label>
      </div>
      <label>
        <span>{t("Sensor type")}</span>
        <select value={nodeType} onChange={(e) => setNodeType(e.target.value as Params["nodeType"])}>
          <option value="fusion">{t("PMS5003 + BME688 (fusion)")}</option>
          <option value="pms5003">{t("PMS5003 only (particulate)")}</option>
          <option value="bme688">{t("BME688 only (gas proxy)")}</option>
        </select>
      </label>
      <p className="hint">{t("Area, wind and sensor assumptions come from the Monte Carlo tab.")}</p>
      <ProgressButton onClick={go} share={share} busy={busy} disabled={busy}>
        {busy ? `${t("Designing the network…")} ${Math.round((share ?? 0) * 100)}%` : t("Check feasibility")}
      </ProgressButton>
      {error && <p className="error">{error}</p>}
      {res && (
        <div className={`verdict verdict-${res.verdict}`}>
          <p className="verdict-badge">{verdictText[res.verdict]}</p>
          {res.reason && <p>{t(res.reason)}</p>}
          {res.outcome && (
            <>
              <p className="verdict-main"><strong>{pct(res.outcome.end_to_end)}</strong> {t("end-to-end alerts within {m} min", { m: n(res.inputs.target_minutes) })}</p>
              <p className="hint">{t("95% CI: {a} – {b}", { a: pct(res.outcome.ci95[0]), b: pct(res.outcome.ci95[1]) })} · {t("required {r}", { r: pct(res.inputs.required, 0) })} · {t("{n} simulated fires", { n: n(res.outcome.scenarios) })}</p>
            </>
          )}
          <dl className="readout">
            <div><dt>{t("Sensors")}</dt><dd>{res.network.sensors}</dd></div>
            <div><dt>{t("Gateways")}</dt><dd>{res.network.gateways ?? (res.network.sensors ? 1 : 0)}</dd></div>
            <div><dt>{t("Estimated cost")}</dt><dd>{eur(res.network.cost_total)}</dd></div>
            <div><dt>{t("Budget")}</dt><dd>{eur(res.inputs.budget_eur)}</dd></div>
            {res.outcome?.delivery_given_detection != null && <div><dt>{t("Radio delivery, when detected")}</dt><dd>{pct(res.outcome.delivery_given_detection)}</dd></div>}
            {res.limiting_factor && <div><dt>{t("Main limiting factor")}</dt><dd>{t(CAUSE_LABEL[res.limiting_factor])}</dd></div>}
          </dl>
          {res.cost_curve.length > 1 && (
            <LineChart
              title={t("Detection within target versus cost, as the optimizer adds sensors")}
              points={res.cost_curve.map((p) => ({ x: p.cost_total, y: p.p_validation }))}
              xLabel="€"
              yLabel={t("detected")}
              xFormat={(x) => `${Math.round(x / 100) / 10}k`}
              yFormat={(y) => `${n(y * 100)}%`}
              showDots
              height={160}
            />
          )}
          {res.network.nodes.length > 0 && <p className="hint">{t("The proposed network is now on the map and in the Monte Carlo tab.")}</p>}
        </div>
      )}
    </div>
  );
}
