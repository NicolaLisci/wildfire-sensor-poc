import type { FeasibilityResult } from "../api";
import { useI18n } from "../i18n.tsx";
import { LineChart } from "./LineChart";
import { CAUSE_LABEL } from "./ResultsPanel";

/** Feasibility verdict: outcome, network, cost, limiting factor and cost curve. */
export function Verdict({ res, onDetails }: { res: FeasibilityResult; onDetails?: () => void }) {
  const { t, pct, eur, n } = useI18n();
  const verdictText = { feasible: t("Feasible"), borderline: t("Borderline"), not_feasible: t("Not feasible") };
  return (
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
        <div><dt>{t("Estimated cost")}</dt><dd>{eur(res.network.cost_total)}</dd></div>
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
          height={150}
        />
      )}
      {onDetails && <button type="button" className="link" onClick={onDetails}>{t("All the details")}</button>}
    </div>
  );
}
