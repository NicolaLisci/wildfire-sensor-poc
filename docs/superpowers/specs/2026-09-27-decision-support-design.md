# Decision-support and feasibility layer — Design

Date: 2026-09-27 · Status: approved by Nicola (request "definisci un piano e implementa")
Source: ChatGPT handoff "evolve wildfire simulator into a decision-support / feasibility tool".
Builds on: `2026-09-27-simulator-v1-design.md` (pipeline unchanged).

## 1. Purpose

Turn the simulator into a tool that answers, under declared assumptions:
is the network feasible, how robust is that conclusion, what is preventing
success, which assumption matters most, what to measure next. Results stay
comparative decision support, never predictions.

## 2. Scope of this iteration (phases A–C)

| Handoff priority | Delivered here |
|---|---|
| P1 confidence intervals | Wilson 95 % CI for every scenario proportion; CI of the mean for end-to-end alert |
| P2 adaptive Monte Carlo | `monte_carlo.mode: adaptive`, doubling stages, stop on CI half-width, presets |
| P3 parameter uncertainty | outer parameter sets × inner scenarios, optional robustness run |
| P4 feasibility mode | guided tab: target, probability, budget, sensor → feasible network or best achievable |
| P5 end-to-end metric | primary metric = end-to-end alert within target; funnel detection → radio → end-to-end |
| P6 failure analysis | expected share of failures by cause, overall and per ignition cell |
| P7 tornado sensitivity | low/high effect of key assumptions on the primary metric |
| P8 what to measure next | ranking = effect × provenance weight, HIGH/MEDIUM/LOW |
| P12 Pareto (light) | cost vs probability curve from the greedy trace; non-dominated points |
| P15 result hierarchy | outcome, network, confidence, main risks, then advanced metrics |
| P16 study | `study.json` export/import (config, layout, results, analyses, notes) |

Backlog (not in this iteration, reason):

| Priority | Blocker / reason |
|---|---|
| P9 ERA5 weather | **done 2026-09-27** for Sibiri: `scripts/fetch_era5_climatology.py`, weather model `era5`, source ERA5-LAND-TS; other places need the script run locally (token stays on Nicola's machine) |
| P10 terrain radio | needs a DEM (Copernicus GLO-30) pipeline and a second `RadioModel`; separate spec |
| P11 multi-gateway, P12 full Pareto | after single-gateway decision support is used |
| P13 calibration profiles | needs field measurements; config already supports `provenance: measured` |
| P14 false positives | needs a model of non-fire sources; separate model layer and spec |

## 3. Statistics

- Scenario proportions (P(detection), P(within t)): Wilson score interval,
  z = Φ⁻¹(1 − α/2), default 95 %.
- End-to-end alert within target is the mean of per-scenario probabilities
  (detection in time × delivery probability): interval = mean ± z·s/√n,
  clipped to [0, 1]; for a 0/1 outcome this reduces to the normal
  approximation, so Wilson is used when every value is 0 or 1.
- Output: new `metrics.ci95` mirroring the metric names
  (`p_detection`, `p_within[t]`, `p_alert`, `p_alert_within_target`) as
  `[low, high]`; existing fields unchanged (backwards compatible).

## 4. Adaptive Monte Carlo

- Config: `monte_carlo.mode` fixed|adaptive, `min_scenarios` 500,
  `max_scenarios` 20 000 (also capped by the server limit),
  `confidence` 0.95, `target_half_width` 0.02.
- Stages 500, 1 000, 2 000, 4 000 … (doubling, capped). After each stage the
  CI half-width of the primary metric is checked; the run stops at the first
  stage at or below the target.
- Scenarios are drawn in order from the scenario stream and noise is
  chunk-invariant, so an adaptive run that stops at N gives exactly the same
  numbers as a fixed run of N scenarios (test-enforced).
- Result records `metrics.adaptive = {stopped_at, target_half_width, achieved_half_width, reason}`.
- UI presets: Fast ±5 pp, Balanced ±2 pp, High confidence ±1 pp, Custom
  (fixed count, as before).

## 5. End-to-end funnel and failure analysis

Per scenario i with first detection time T_i and delivery probability
D_i = 1 − Π(1 − PDR_j) over nodes detecting within target:

- success_i = D_i if T_i ≤ target else 0 (expected, radio is probabilistic)
- failure causes (expected shares, summing to 1 − success):
  `no_detection` (never detected in the horizon), `late` (detected after
  the target), `radio` (in time but not delivered: 1 − D_i).
- Output `failures = {share: {...}, of_failures: {...}}` and a per-cell
  grid of expected shares for the map (`failure_map`), same grid as the
  heatmap.
- Funnel: detection ≤ target → radio delivery given detection
  (= e2e / detection) → end-to-end.

## 6. Parameter uncertainty, tornado, validation priorities

- New config section `uncertainty`: for each key assumption a
  `{low, high, provenance, source}` range (declared assumptions):
  `plume.ground_fraction` 0.005–0.05, `sensors.pms.gain` 0.5–1.5,
  `sensors.pms.pm_threshold_ug_m3` 15–50, `sensors.bme.voc_threshold`
  15–60, `fire.ros_ms` 0.02–0.12, `radio.path_loss_exponent` 2.5–3.5,
  `radio.shadowing_sigma_db` 4–10.
- Tornado: for each parameter, two runs (low, high) with everything else at
  the base value and the same seed (common random numbers), N scenarios
  (default 1 000). Effect = metric(high) − metric(low); sorted by |effect|.
- Validation priorities: score = |effect| × w(provenance) with
  w = 1 assumed, 0.5 literature, 0.2 measured; HIGH ≥ 0.10, MEDIUM ≥ 0.03,
  else LOW; each parameter maps to a concrete experiment text.
- Robustness (P3): K parameter sets (default 16) drawn uniformly in the
  ranges (seeded, Latin-hypercube style stratification per parameter), each
  with N inner scenarios (default 500), same scenario seed. Output: median,
  p10, p90 of the primary metric and the full list.

## 7. Feasibility workflow

Inputs: current study area, target minutes, required end-to-end
probability, budget (EUR), sensor type. Steps:
1. max nodes from budget: floor((budget − gateway) / cost per node).
2. greedy optimizer with that cap (target probability = required).
3. validation Monte Carlo (adaptive, Balanced) on the chosen layout.
4. verdict: feasible if CI lower bound ≥ required and cost ≤ budget;
   "borderline" if the estimate ≥ required but the lower bound is not;
   else not feasible with the best achievable probability.
5. limiting factor: dominant failure cause; cost curve: greedy trace as
   (nodes, cost, probability), non-dominated points marked.
Runs as a background job with progress.

## 8. Study bundle

`study.json`: `{kind: "wildfire-network-study", version: 1, created,
model_version, name, notes, params, config, nodes, gateway, last_run,
tornado, robustness, feasibility}`. Export downloads it; import restores
the UI state. No server storage.

## 9. API

| Endpoint | Purpose |
|---|---|
| POST /api/jobs/montecarlo | unchanged; supports adaptive mode |
| POST /api/jobs/tornado | tornado + validation priorities |
| POST /api/jobs/robustness | parameter-uncertainty propagation |
| POST /api/jobs/feasibility | guided feasibility |

## 10. Testing

Unit: Wilson interval against known values; adaptive stop N equals a fixed
N run; failure shares sum to 1 − success; tornado sign on a monotone
parameter (higher PM threshold → lower detection); validation ranking;
robustness percentiles ordered; feasibility with a generous budget is
feasible and with a tiny budget is not. API: each job endpoint. e2e:
presets, CI shown, funnel, failure layer, tornado chart, feasibility card,
study export/import round trip.
