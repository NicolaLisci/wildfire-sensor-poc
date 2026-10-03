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

## Using the app

One screen, three steps (redesign 2026-09-27):

1. **Where** — search a place or use the map centre; set the radius.
2. **Goal** — alert within how many minutes, in what share of fires, for
   what budget. **Design the network** proposes the smallest network within
   budget and checks it on independent simulated fires (verdict, CI,
   limiting factor, cost curve). **Evaluate the network on the map**
   simulates the sensors currently on the map (add, drag, tap to remove).
3. **Result** — the verdict or the outcome; "All the details" opens the
   funnel, failure causes, false alarms from background air and risks.

**Advanced** (collapsed) holds sensor assumptions, wind mode (local
climate by default where available), territory data toggles (on),
precision and manual placement, and study export/import. **Explore
further** opens the single-fire playback, the sensitivity analyses
(tornado, robustness, sweeps), the network comparison and the sensor node.

## Territory data

With the "Territory data" toggles (on by default in the UI) the simulator
uses, for the chosen area, downloaded on first use and then cached:

- **Vegetation** (ESA WorldCover 10 m): no ignitions on water, bare
  ground or buildings; spread factor per land-cover class (assumed values
  in `fire.fuel_ros_factor`).
- **Slope** (Copernicus DEM 30 m): spread × exp(3.533·tan θ^1.2) at the
  ignition (FBP), capped at 5×.
- **Radio with terrain** (Copernicus DEM): diffraction loss of the dominant
  obstacle between node and gateway (ITU-R P.526 knife edge).
- **Past fires** (EFFIS): burnt areas raise the ignition risk around them
  (with "ignitions near roads and buildings").
- **Local climate** (ERA5-Land): each fire draws a real hour of the fire
  season; downloaded on demand when the server has Copernicus credentials.

Every run lists these datasets and their versions in `results.data_sources`.


## Historical validation — Sardegna CFVA

The **Historical validation** view compares the current sensor layout with the
official Sardegna Geoportale / CFVA burned-area perimeter series (2005–2025).

On first use the backend downloads and caches the annual perimeter ZIP files
registered in `data/sardegna_open_data_manifest.json`. Raw archives remain
outside git.

The metric is intentionally named **representative-point proxy coverage**:
each burned-area polygon is reduced to the centre of its source bounding box
and counted as spatially covered when that representative point lies within
the chosen proxy radius of a sensor.

This is useful for retrospective siting comparisons, e.g. comparing two
network layouts against the same historical geography. It is **not** a claim
that the sensor would have detected that historical fire. The public perimeter
dataset does not provide a validated ignition coordinate, smoke trajectory,
first-report timestamp or detection latency.

Run from the UI via **Explore further → Historical validation**. Select
2005–2025 (or a subset) and a proxy radius. Results include overall coverage,
annual coverage, covered/event counts and nearest-node distances.

## Decision support

Design: `docs/superpowers/specs/2026-09-27-decision-support-design.md`.

- **Primary outcome**: end-to-end alerts within the target (detected in
  time *and* delivered by radio), with a 95 % confidence interval.
- **Precision presets**: Fast / Balanced / High run an adaptive Monte Carlo
  that stops when the interval half-width reaches ±5 / ±2 / ±1 points (up
  to 20 000 fires); an adaptive stop at N equals a fixed run of N.
- **Funnel and failures**: detection in time → delivery given detection →
  end-to-end; missed fires split into no detection, late detection, radio
  non-delivery, also as a map layer.
- **Main risks**: derived from parameter provenance (e.g. sensors not
  field-calibrated, ground smoke fraction assumed, flat-terrain radio).
- **Tornado and what to measure next**: each key assumption in
  `uncertainty.ranges` at its low and high value with the same fires; the
  ranking weights the effect by provenance.
- **Robustness**: 16 assumption sets (Latin hypercube) × 500 fires: median
  and 10th–90th percentile of the outcome.
- **Feasibility**: target, required share and budget → the greedy
  optimizer proposes the smallest network within budget, an adaptive
  validation run gives the verdict (feasible / borderline / not feasible),
  the limiting cause and a cost–probability curve.
- **Study**: export/import of parameters, sensors, results and analyses as
  one versioned JSON file.

## Metrics

| Metric | Meaning |
|---|---|
| `p_detection` | share of scenarios where at least one node alerts within the horizon (60 min) |
| `p_within[T]` | share detected within T minutes |
| `median_min`, `p90_min` | latency of the first alert, among detected scenarios |
| `p_alert` | share where the alert also reaches the gateway: 1 − Π(1 − PDR) over detecting nodes |
| `p_alert_within_target` | **primary**: end-to-end alert within the target (detected in time and delivered) |
| `ci95` | 95 % intervals: Wilson for proportions, CI of the mean for delivery probabilities |
| `adaptive` | where an adaptive run stopped and why |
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
