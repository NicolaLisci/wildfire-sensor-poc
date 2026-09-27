# Performance report — Monte Carlo (2026-09-27)

Benchmark: `benchmarks/benchmark_montecarlo.py` (same config and seed every run).
Machine: Apple Silicon laptop, Python 3.14, NumPy 2.5.3, SciPy 1.18.1.

## Baseline (MODEL_VERSION 1.2.0, before this work)

| Case | Scenarios × nodes | Time |
|---|---|---:|
| small | 1 000 × 25, r = 1 km | 0.17 s |
| medium | 10 000 × 25, r = 1 km | 1.66 s |
| worst | 10 000 × 100, r = 3 km, random wind | 6.09 s |

Railway (1 vCPU): worst ≈ 29.6 s. Render free (0.1 CPU): worst ≈ 131 s.

Worst-case split (stage wrappers): plume concentration 29 %, sensor noise 29 %,
sensor lag loop 15 %, anomaly score 10 %, first detection 8 %, sample-and-hold
5 %, aggregate < 0.1 %. The work is proportional to scenario × node × time
cells: 10 000 × 100 × 121 = 121 M in the worst case.

## Tried and rejected

- **`scipy.signal.lfilter` for the sensor lag.** Equivalent to 1e-12, but not
  faster: 1.2 ms vs 1.0 ms per 248k-cell chunk, 11.2 vs 11.5 ms on a single
  20 000 × 121 array. The NumPy loop is already vectorised over rows and
  memory-bound; kept the loop, kept the equivalence test.
- **RNG initialisation as the noise bottleneck.** The noise stage mostly pays
  for drawing 242 M normal values (two channels), not for creating generators.

## Implemented: skip fire–sensor pairs that cannot alert

`simulation/core/detection.py` (`score_upper_bound`, `skip_margin`,
`_pairwise`). For every (scenario, node) pair an upper bound of the
noise-free anomaly score over the horizon is computed from the plume
equations with worst-case choices (maximum emission, smallest spread in the
denominator, widest spread in the crosswind exponent; advective term zero
when upwind or arriving after the horizon; diffusive puff kept whenever it
can arrive). Sensor lag and sample-and-hold never exceed their input
maximum. A pair is evaluated only if this bound exceeds a margin below the
threshold chosen so that, even with the configured sensor noise, the expected
number of detections that could differ in the whole run is below 1e-3.

Evaluated pairs use the same noise streams (channel, 50-scenario block, node)
as before, so their numbers are unchanged. `SIM_PRUNE=off` disables the skip.

| Case | Pairs evaluated | Before | After | Speed-up |
|---|---:|---:|---:|---:|
| medium | 67 % | 1.66 s | 1.59 s | 1.05× |
| worst | 15 % | 6.09 s | 3.23 s | 1.9× |

Memory: peak RSS unchanged (~147 MB process, NumPy working set ~25 MB).

Equivalence: `tests/test_pruning.py` compares metrics, node contributions and
latency histograms with and without skipping on four configurations
(1 km default, 3 km × 60 nodes random wind, PMS-only persistence 1,
BME-only calm wind) and checks that the bound is above the noise-free score.
Golden cross-platform values are unchanged.

## Next candidates (not done)

- The remaining worst-case time is dominated by pairs near the fire; the
  diffusive-puff bound is loose (every pair within 1 080 m is kept). A tighter
  bound could skip more.
- Adaptive Monte Carlo (stop when the confidence interval is narrow enough)
  reduces the scenario count itself; planned in the decision-support roadmap.
