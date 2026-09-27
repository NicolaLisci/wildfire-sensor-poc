import type { JobProgress } from "../api";
import { useI18n } from "../i18n.tsx";

/** Live status of the placement optimiser job, with a cancel button. */
export function OptimizerProgress({ progress, target, onCancel }: { progress: JobProgress | null; target: number; onCancel: () => void }) {
  const { t, pct } = useI18n();
  const p = progress ?? {};
  let label = t("Waiting for a free slot…");
  let share = 0;
  if (p.phase === "training" || p.phase === "validation") {
    share = (p.done ?? 0) / Math.max(p.total ?? 1, 1);
    label = p.phase === "training"
      ? t("Scoring candidate positions on training fires: {d} of {n}", { d: p.done ?? 0, n: p.total ?? 0 })
      : t("Scoring candidate positions on validation fires: {d} of {n}", { d: p.done ?? 0, n: p.total ?? 0 });
  } else if (p.phase === "adding") {
    share = Math.min(1, (p.p_validation ?? 0) / Math.max(target, 1e-9));
    label = t("{n} sensors placed, {p} of validation fires detected in time", { n: p.n ?? 0, p: pct(p.p_validation ?? 0) });
  }
  return (
    <div className="optimizer-progress" role="status" aria-live="polite">
      <div className="progress-track" aria-hidden="true"><span style={{ width: `${Math.round(share * 100)}%` }} /></div>
      <p>{label}</p>
      <button type="button" className="link" onClick={onCancel}>{t("Cancel")}</button>
    </div>
  );
}
