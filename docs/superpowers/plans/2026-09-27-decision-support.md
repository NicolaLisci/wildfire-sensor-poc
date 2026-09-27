# Decision-support layer — Implementation Plan

> Execute inline, TDD per task, commit and push per task.

**Spec:** `docs/superpowers/specs/2026-09-27-decision-support-design.md`

## Global constraints
- Results unchanged for existing fixed runs (golden tests stay green); new fields are additive.
- Every new assumption is a `Param` with provenance; new UI strings in IT/EN (i18n test).
- Heavy work only through the job queue (`HEAVY`), with progress.
- Nothing changes size while interacting (e2e stable-size rules).

## Tasks
1. **stats**: `simulation/core/stats.py` (Wilson, mean CI); `metrics.ci95`. Tests: known Wilson values, CI contains estimate, width shrinks with n.
2. **adaptive**: config fields, runner stages, `metrics.adaptive`. Tests: adaptive stop N == fixed N; stops earlier for loose target; respects max.
3. **funnel + failures**: per-scenario success/causes, `failures`, `failure_map`, funnel fields. Tests: shares sum, causes consistent with metrics.
4. **uncertainty ranges + tornado + priorities**: config `uncertainty`, `analysis.py`, job endpoint. Tests: monotone sign, ordering, ranking labels.
5. **robustness**: outer sampling, job endpoint. Tests: deterministic, percentiles ordered.
6. **feasibility**: budget cap, optimizer, validation, verdict, cost curve, job endpoint. Tests: generous vs tiny budget.
7. **UI results hierarchy**: primary e2e with CI, funnel, main risks, presets, failure map layer.
8. **UI analyses**: tornado chart + priorities in Sensitivity tab; robustness button.
9. **UI feasibility tab** + cost curve; **study export/import**.
10. **docs + e2e + deploy verification** on Railway; SB checkpoint.
