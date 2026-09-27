# Wildfire Sensor Network Simulator V1 — user guide

> **Notice.** V1 uses declared parametric models. Its numbers are
> comparative decision support under the assumptions recorded in each run,
> not predictions of real-world performance. The most uncertain inputs are
> the outdoor smoke response of the PMS5003 / BME688 and the share of smoke
> that stays near the ground (`plume.ground_fraction`).

Design: `docs/superpowers/specs/2026-09-27-simulator-v1-design.md`.
Decision record: `docs/adr/0001-parametric-v1.md`.

## Run it

```bash
make install                       # Python env with uv
make ui-install && make ui-build   # build the web UI once
make run                           # http://localhost:8000
```

Command line, without the UI:

```bash
python simulation/simulator.py --config simulation/configs/sibiri_v1.yaml \
    --scenarios 10000 --nodes 30 --placement hex \
    --set weather.model=monte_carlo --set sensors.pms.pm_threshold_ug_m3=40
python simulation/simulator.py --config simulation/configs/sibiri_v1.yaml --placement optimized
python simulation/simulator.py --config simulation/configs/sibiri_v0.json   # frozen v0 baseline
```

Every run writes `simulation/results/<run_id>/run.json` with the resolved
configuration (value + provenance for every parameter), seed, model
version, git commit, timestamp and results. Same config and seed give the
same results.

## Online deployment

`Dockerfile` builds the UI and the API into one image. It runs on Railway
(`railway.json`: Dockerfile build, health check `/api/health`, one replica,
sleep when idle; the service waits for CI before deploying). Render free
(0.1 CPU) was dropped on 2026-09-27: heavy runs took 4-5x longer.
Environment:

| Variable | Default | Meaning |
|---|---|---|
| `SIM_MAX_SCENARIOS` | 100 000 locally, 20 000 in the image | max scenarios per request |
| `SIM_OPTIMIZER` | on | set `off` to hide optimized placement on a slow host |
| `SIM_OPT_MAX_SCENARIOS` | none locally, 800 in the image | cap on optimizer training/validation scenarios |
| `SIM_CELL_BUDGET` | 250 000 | cells held per computation chunk (memory bound) |
| `SIM_RESULTS_DIR` | `simulation/results`, `/tmp/results` in the image | where run records are written |

The service sleeps after inactivity and the disk is
ephemeral: download a run's JSON from the results drawer to keep it.

## Pipeline

```text
study area + optional risk layer (OSM)
  -> ignition (uniform | risk_based)
  -> weather (fixed | monte_carlo)
  -> fire emission (simple circular spread)
  -> parametric plume -> PM2.5 at each node over time
  -> sensor response (lag, sampling, noise) -> anomaly score (PM, VOC proxy, T)
  -> first detection time per node
  -> LoRa delivery probability per node
  -> metrics, heatmap, cost
```

## Metrics

| Metric | Meaning |
|---|---|
| `p_detection` | share of scenarios where at least one node alerts within the horizon (60 min) |
| `p_within[T]` | share detected within T minutes |
| `median_min`, `p90_min` | latency of the first alert, among detected scenarios |
| `p_alert` | share where the alert also reaches the gateway: 1 − Π(1 − PDR) over detecting nodes |
| `p_alert_within_target` | same, counting only nodes detecting within the target |
| `coverage_share` | share of heatmap cells with P(detection < target) ≥ `detection.gap_threshold` |
| heatmap | P(detection < target) by ignition cell; empty below `min_heatmap_samples` |
| node contribution | share of first detections made by each node |
| cost | BOM + installation per node, gateway, cost/km², cost per protected hectare |

## Provenance legend

| Tag | Meaning |
|---|---|
| `measured` | measured by this project (none yet except the study centre) |
| `literature` | from a datasheet, standard or paper listed in `docs/data-sources.md` |
| `assumed` | our assumption; edit it in config and test it in the sensitivity tab |
| `simulated` | produced by a model run |

A plain scalar in YAML or the API is recorded as `assumed` with source
`config override`.

## Swapping a model

Each stage is a protocol in `simulation/core/`: `FireModel`
(`fire.py`), `SmokeModel` (`plume.py`), `SensorModel` (`sensors.py`),
`RadioModel` (`radio.py`), `IgnitionModel`, `WeatherModel`. Implement the
protocol, register it in the matching `build_*` function and select it
from config (`fire.model`, `plume.model`, `radio.model`). Stubs exist for
`FarsiteAdapter`, `QuicFireAdapter`, `WrfSfireAdapter`, `HysplitAdapter`,
`Ns3LoRaAdapter`. Bump `MODEL_VERSION` when a model or default changes.

## Known limits of V1

- Flat terrain; no slope, aspect or fuel map.
- One gateway, no LoRaWAN MAC, collisions or duty cycle.
- The plume has no plume rise; `ground_fraction` stands in for it and
  dominates the absolute numbers.
- No outdoor calibration of the sensors.
- Greedy optimiser, single objective with a probability constraint.
