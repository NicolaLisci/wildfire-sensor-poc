# Wildfire Sensor Network Simulator V1 — Design

Date: 2026-09-27
Status: approved (design), implementation pending
Owner: Nicola Lisci

## 1. Purpose

Build an interactive software simulator to design wildfire early-warning
sensor networks, first for the Sibiri area (Sardinia, Italy, centre
39.479912 N, 8.571033 E). The simulator answers, under stated assumptions:

- how many nodes are needed and where;
- probability and latency of detection;
- influence of wind, terrain and vegetation;
- differences between sensors (PMS5003, BME688) and fusion of both;
- LoRa link reliability node → gateway;
- cost per km² and the cost / coverage / latency trade-off.

V1 is a light, modular, reproducible baseline built on **declared
parametric models**. Its results are decision-support material and are
never real predictions. Every model is behind an interface so that it can
be replaced later (HYSPLIT, FARSITE/FlamMap/QUIC-Fire, ns-3 LoRaWAN).

Baseline state of the repository: `simulation/simulator.py` holds the v0
Monte Carlo model (pure Python, JSON config `simulation/configs/sibiri_v0.json`,
documented in `simulation/README.md`). V1 keeps v0 runnable and
bit-identical: the v0 code moves to `simulation/legacy_v0.py`, the CLI in
`simulation/simulator.py` dispatches on the config format (JSON → v0,
YAML → V1), and a regression test pins the documented v0 baseline
(25 hex nodes, seed 42, 10 000 scenarios → 27.2 % detected within 60 min).

## 2. Non-goals (V1)

- Physical accuracy of fire spread or smoke dispersion.
- Integration of FARSITE, FlamMap, QUIC-Fire, WRF-SFIRE, HYSPLIT, ns-3.
- DEM, slope, aspect, fuel maps (interfaces exist, layers are optional).
- Multi-gateway routing, LoRaWAN MAC, duty cycle, collisions.
- NSGA-II or other multi-objective optimisers (greedy only).

## 3. Repository layout

```
pyproject.toml                  uv-managed Python project (numpy, scipy, fastapi, pydantic, pyyaml)
Makefile                        dev, test, ui, run targets
CLAUDE.md / AGENTS.md           agent instructions for this repo (AGENTS.md is a symlink)
docs/
  superpowers/specs/            design specs (this file)
  superpowers/plans/            implementation plans
  adr/                          architecture decision records
  data-sources.md               source registry (extended with simulation sources)
  simulator-v1.md               user guide: how to run, what the numbers mean, caveats
simulation/
  __init__.py                   MODEL_VERSION
  config.py                     Pydantic schema of the YAML config, Param with provenance
  geo.py                        lat/lon <-> local ENU metres, circle helpers
  core/
    terrain.py                  StudyArea, optional layers (risk raster), OSM feature loader
    ignition.py                 UniformIgnition, RiskBasedIgnition
    weather.py                  FixedWeather, MonteCarloWeather
    fire.py                     FireModel protocol, SimpleSpreadModel, adapter stubs
    plume.py                    SmokeModel protocol, ParametricPlumeModel, HysplitAdapter stub
    sensors.py                  SensorModel protocol, first-order response, fusion score
    radio.py                    RadioModel protocol, SimpleLoRaLink, Ns3LoRaAdapter stub
    detection.py                per-scenario detection on the time grid
    monte_carlo.py              chunked scenario runner, metrics, heatmap, run record
    cost.py                     cost model
  models/
    pms5003.py                  parameter set with provenance
    bme688.py                   parameter set with provenance
    sx1262.py                   parameter set with provenance
  optimization/
    placement.py                hex, square, random, risk_based, manual, optimized (greedy)
    objectives.py               objective / constraint helpers
  api/
    server.py                   FastAPI app, serves ui/dist when built
    schemas.py                  request / response models
  data/sibiri/
    README.md                   provenance of every file
    osm_features.geojson        roads / buildings / landuse from OSM (fetched by script)
  configs/
    sibiri_v0.json              existing v0 baseline (unchanged)
    sibiri_v1.yaml              full V1 defaults
  results/                      saved runs (git-ignored, .gitkeep)
  simulator.py                  CLI: dispatches JSON config → v0, YAML config → V1
  legacy_v0.py                  unchanged v0 model kept for comparison
scripts/
  fetch_osm_sibiri.py           Overpass download → data/sibiri/osm_features.geojson
tests/                          pytest (unit per module + API)
ui/                             React + Vite + TypeScript + Leaflet
.github/workflows/ci.yml        pytest + ui build
```

## 4. Coordinate system and study area

- All models work in a local East-North frame in metres centred on the
  study centre; conversion lat/lon ↔ metres uses an equirectangular
  approximation (error < 0.1 % at 1 km, adequate for V1).
- `StudyArea(center_lat, center_lon, radius_m)` with default radius 1000 m.
  `contains(x, y)`, `area_km2`, `grid(cell_m)` helpers.
- Optional layers implement `Layer.sample(x, y) -> ndarray`. V1 ships a
  `RiskLayer` raster. DEM/slope/aspect/fuel are declared in the config
  schema as optional paths and ignored when absent.

### 4.1 Any location (added 2026-09-27)

The study centre is a config value (`area.center_lat`, `area.center_lon`,
`area.name`), Sibiri is only the default. Requirements:

- the UI finds a place by name through `GET /api/geocode?q=` (backend
  proxy to OpenStreetMap Nominatim with an identifying User-Agent, at most
  one request per second per the Nominatim usage policy) or takes the
  current map centre;
- the risk layer uses the bundled Sibiri file when the requested disc lies
  inside its coverage, otherwise downloads OSM features from Overpass for
  radius + 500 m and caches them in `simulation/data/osm_cache/`
  (git-ignored) keyed by rounded centre and radius; on failure it falls
  back to the synthetic layer and says why in `provenance`;
- the gateway defaults to the study centre (`radio.gateway_lat/lon` null);
- the local frame wraps longitude differences across the antimeridian and
  rejects |latitude| > 80° (equirectangular error too large);
- weather, fuel, emission and cost defaults stay Mediterranean
  assumptions; the UI says so when the centre is not Sibiri.

## 5. Ignition model

Interface: `IgnitionModel.sample(n, rng) -> (x[n], y[n])`.

- `UniformIgnition`: uniform in the disc.
- `RiskBasedIgnition`: rejection sampling proportional to the risk raster.

Risk raster (`core/terrain.py`): sum of Gaussian kernels around features
with configurable weights and length scales:

| feature | source | default weight | default scale |
|---|---|---|---|
| roads / tracks | OSM `highway` | 1.0 | 150 m |
| buildings | OSM `building` | 1.0 | 150 m |
| agricultural land | OSM `landuse` in {farmland, farmyard, orchard, vineyard} | 0.5 | 200 m |
| historical fire density | not available in V1 | 0 | — |
| background | constant | 0.2 | — |

All weights are `assumed`. If `osm_features.geojson` is absent the layer
falls back to a synthetic configuration (`assumed`) described in the
config, and the UI shows the provenance.

## 6. Weather model

`Weather` = (wind_dir_deg [meteorological, direction the wind blows FROM],
wind_speed_ms, temperature_c, rh_pct).

- `FixedWeather`: constant values.
- `MonteCarloWeather`: each field drawn from a configurable distribution
  (`uniform(a,b)`, `normal(mu,sigma)`, `vonmises(mu_deg,kappa)` for
  direction, `lognormal(mu,sigma)` for speed). Defaults are `assumed`;
  ERA5 integration is a future source.

## 7. Fire model

Interface: `FireModel.emission_rate(t_s) -> ug/s of PM2.5` (per scenario,
vectorised over t).

`SimpleSpreadModel`: circular growth, radius = ROS × t. Fuel burns where
the front advances: consumption = 2πR × ROS × fuel_load (kg/s), emission =
consumption × EF_PM2.5. Growth stops at `max_area_m2`, then emission decays
linearly to zero over `t_burn`. Parameters:

| parameter | default | provenance |
|---|---|---|
| ROS (rate of spread) | 0.05 m/s | assumed (order of magnitude for Mediterranean shrub, low wind) |
| fuel_load | 1.5 kg/m² | assumed |
| EF_PM2.5 | 12 g/kg | literature-derived (Urbanski 2014, temperate forest range 10–20 g/kg) |
| t_burn | 600 s | assumed |
| max_area_m2 | 2 ha | assumed (cap for early-detection horizon) |

Adapters `FarsiteAdapter`, `QuicFireAdapter`, `WrfSfireAdapter` exist as
classes implementing the protocol and raising `NotImplementedError`.

## 8. Smoke / plume model (parametric, declared)

Interface: `SmokeModel.concentration(sx, sy, t, scenario) -> ndarray
[n_scen, n_sensors, n_t]` of PM2.5 in µg/m³, plus `voc_proxy` derived.

`ParametricPlumeModel`, Gaussian-plume shape with anisotropy:

- downwind distance s and crosswind offset c of each sensor from the
  ignition, in the frame rotated by wind direction;
- σy(s) = a_y s (1 + b_y s)^-½, σz(s) = a_z s (1 + b_z s)^-½, Briggs (1973)
  rural class D (a_y 0.08, b_y 0.0001, a_z 0.06, b_z 0.0015), `literature`;
- C = Q(t_eff) / (π u_eff σy σz) × exp(−c²/2σy²) × ramp(t − t_arr) for s > 0;
- t_arr = s / u_eff; ramp is a linear rise over `arrival_ramp_s` (assumed);
- area source: σ0 = fire radius / 2 added in quadrature to σy (σ0/2 to σz);
- `ground_fraction` (assumed 0.02) scales the emission that stays near the
  ground; it stands in for plume rise and is the main calibration knob;
- calm-wind / upwind handling: the advective term is weighted by
  clip(u / `calm_transition_ms`, 0, 1); an isotropic diffusive puff
  (front speed `calm_speed_ms`, radial σ = calm_speed · t / 2, vertical
  depth `mixing_height_m`) is weighted by 1 − 0.95 · that weight
  (`windy_diffusive_share` = 0.05); u_eff = max(u, u_min);
- optional `terrain_factor` hook (1.0 in V1) reserved for slope effects.

`HysplitAdapter` implements the protocol and raises `NotImplementedError`.
The UI labels the plume "parametric plume model (not physical)".

## 9. Sensor models

Interface: `SensorModel.respond(conc, dt, rng) -> readings` and
`SensorModel.anomaly(readings) -> score`.

Common response chain: warm-up (readings invalid before `warmup_s`),
first-order lag `tau_s`, sampling every `sampling_interval_s`, additive
Gaussian noise `noise_sigma`, background level `background`.

**PMS5003** (`models/pms5003.py`): PM1, PM2.5, PM10 derived from the plume
PM2.5 with fixed ratios (assumed 0.7 / 1.0 / 1.3 for smoke); sensitivity
gain (assumed 1.0); noise σ 3 µg/m³ (assumed, no outdoor characterisation
available); datasheet values (resolution 1 µg/m³, response time ≤ 10 s,
warm-up 30 s) are `literature-derived` (Plantower datasheet).

**BME688** (`models/bme688.py`): outputs gas proxy, T, RH, P. VOC proxy =
`voc_per_pm` × PM2.5 (assumed proportionality; the sensor does not
identify smoke). T and RH anomaly terms exist with weight 0 by default.

**Fusion** (`core/sensors.py`): score = w_pm · clip(ΔPM/thr_pm, 0, 2) +
w_voc · clip(ΔVOC/thr_voc, 0, 2) + w_trh · clip(ΔT/thr_T, 0, 2); detection
when score ≥ `score_threshold` for `persistence_samples` consecutive
samples. Node types: `pms5003`, `bme688`, `fusion` (both).

## 10. Radio model

Interface: `RadioModel.delivery_probability(node_xy, gateway_xy) -> p[n]`.

`SimpleLoRaLink`: log-distance path loss PL = PL0 + 10 n log10(d/d0) with
log-normal shadowing σ; RSSI = P_tx + G_tx + G_rx − PL; margin = RSSI −
sensitivity(SF, BW); PDR_single = Φ(margin/σ); PDR = 1 − (1 − PDR_single)^retries.
SX1262 sensitivity table (SF7–SF12 at 125 kHz) and P_tx are
`literature-derived` (Semtech datasheet). Path-loss exponent n = 2.9 and
σ = 6 dB are `assumed` for rural terrain and adjustable. Terrain
obstruction, Fresnel, SNR are future work; `Ns3LoRaAdapter` stub exists.

## 11. Detection and Monte Carlo

Per scenario: ignition (x, y), weather, fire, plume → concentration on the
time grid (dt 30 s, horizon 3600 s, configurable) → per-node readings →
per-node first detection time (∞ if none). Scenario result:
`detected`, `detection_time_s`, `detecting_node`, `confidence` (score at
detection), `p_alert` (1 − Π(1 − PDR_i) over nodes detecting within the
horizon).

Monte Carlo (`core/monte_carlo.py`): scenarios processed in chunks
(default 500) to bound memory (n_chunk × n_nodes × n_t floats). Metrics:

- P(detection), P(detection < 5/10/15/20/30 min), median and p90 latency;
- P(alert) = P(detection) weighted by delivery;
- heatmap: study area binned in a square grid (default 50 m cells);
  per cell, P(detection < target) over scenarios whose ignition falls in
  the cell; cells with fewer than `min_samples` are null;
- node contribution: share of first detections per node;
- coverage gaps: cells with P(detection < target) < `gap_threshold`.

Run record saved to `simulation/results/<run_id>/run.json`: config
(resolved), seed, MODEL_VERSION, git sha, timestamp, metrics, nodes,
heatmap. `run_id` = timestamp + short hash of config + seed. Same config
and seed reproduce identical results (test-enforced).

## 12. Placement

`placement.py`: `place(strategy, n, area, rng, risk=None, manual=None)`.

- `hex`, `square`: spacing found by bisection so that exactly n nodes fit
  inside the disc (closest achievable);
- `random`: uniform in the disc;
- `risk_based`: weighted sampling from the risk raster with a minimum
  distance (Poisson-disc style);
- `manual`: list of lat/lon;
- `optimized`: greedy on a candidate hex lattice. A training batch
  (default 2000) and an independent validation batch (default 2000) are
  pre-sampled; their hit matrices candidate × scenario are computed once.
  Nodes are added one at a time maximising `P(detection < target)` on the
  training batch; the loop stops when the validation batch meets
  `≥ target_probability` or `max_nodes` is reached. The validation stop
  was added after a 500-scenario in-sample stop reached 0.90 in-sample but
  only 0.75 on 10 000 fresh scenarios. Returns nodes and the trace (train
  and validation P per step).

Gateway: single, default at the study centre, draggable in the UI.

## 13. Cost model

Per node BOM (`assumed` indicative prices, editable in config): MCU,
PM sensor, VOC sensor, LoRa module, battery, solar, PCB, enclosure,
installation. Outputs: hardware cost, deployment cost, total, cost/km²,
cost per protected hectare (area with P(detection < target) ≥ threshold).

## 14. API (FastAPI)

| endpoint | purpose |
|---|---|
| GET /api/config/default | resolved default config with provenance |
| POST /api/placement | nodes for a strategy (lat/lon) |
| POST /api/simulate/montecarlo | run, save, return metrics + heatmap + contributions |
| POST /api/simulate/single | timeline of one scenario: plume grid frames, readings, node states, alert time |
| POST /api/sensitivity | sweep one parameter, return P(det < target) per value |
| POST /api/compare | run several configs, return comparison table |
| POST /api/layers/risk, /api/layers/radio | grids for map overlays |
| GET /api/runs, GET /api/runs/{id} | saved run records |

Long runs execute in a thread pool; requests are synchronous with a
`max_scenarios` guard (100 000).

## 15. UI (React + Vite + TypeScript + Leaflet)

Layout as in the brief: map left, parameters right, results bottom. Tabs:

1. **Monte Carlo**: radius, sensor type, node count, placement, wind
   (fixed or distribution), sensor sensitivity/thresholds, detection
   target, scenario count (100 / 1k / 10k / 100k). Run → metrics, heatmap,
   latency histogram, node contribution, gaps. Save is automatic; a run
   id is shown with a download link.
2. **Single scenario**: click to set ignition, set wind, Play/Pause/step;
   plume frames as an image overlay, node markers change colour with
   state (idle → rising → ALERT), readings panel, alert time.
3. **Sensitivity**: choose parameter and range, chart of
   P(detection < 10 min) versus value.
4. **Compare**: two or more named configurations, table of nodes, cost,
   coverage, P(detection), latency, radio reliability.

Map: OSM tiles, study circle (radius editable), draggable sensor markers
(add on click, remove on right-click), gateway marker, ignition points of
the last run, toggleable layers (heatmap, risk, radio coverage, plume).

Provenance and the "parametric model, not a prediction" notice appear in
the UI header and in every saved run.

## 16. Error handling

- Config validation errors return HTTP 422 with field paths.
- Model adapters not implemented return HTTP 501 with the adapter name.
- Scenario count above the guard returns HTTP 400.
- Missing OSM file falls back to the synthetic risk layer and reports
  `risk_layer.provenance = "assumed/synthetic"` in the response.

## 17. Testing

- pytest per module: geometry round trip, placement counts and spacing,
  plume monotonicity (concentration decreases with distance and crosswind,
  arrival time grows with distance, zero before arrival), sensor lag and
  threshold behaviour, radio PDR monotone in distance, detection of a
  trivial scenario (node right downwind detects within minutes; node far
  upwind does not), Monte Carlo reproducibility (same seed → same
  metrics), cost arithmetic, greedy optimiser reaches the constraint on a
  toy case.
- API tests with `httpx` TestClient on every endpoint with small scenario
  counts.
- UI: `vitest` on pure helpers; build must pass in CI; a manual Playwright
  smoke check of the first deliverable before closing.
- CI: GitHub Actions running `uv sync`, `pytest`, `npm ci && npm run build`.

## 18. Reproducibility and provenance rules

1. Every parameter is a `Param(value, provenance, source, note)`;
   provenance ∈ {measured, literature, assumed, simulated}.
2. The resolved config with provenance is embedded in every run record.
3. `MODEL_VERSION` in `simulation/__init__.py` is bumped whenever a model
   equation or default changes.
4. Random numbers come from a single `numpy.random.Generator` seeded from
   the config.
5. Docs and UI state that V1 outputs are simulated under declared
   assumptions and are not predictions.

## 19. Sources to add to `docs/data-sources.md`

- SIM-WSN-ECOLIND-2025 — "Simulated fire observables as indicators for
  optimizing wireless sensor networks in wildfire risk monitoring",
  Ecological Indicators, 2025 (main methodological reference).
- SIM-OSU-LORA — Oregon State University wildfire LoRa project.
- SIM-FLAMMAP, SIM-WRF-SFIRE, SIM-QUICFIRE-TOOLS, SIM-HYSPLIT,
  SIM-NS3-LORAWAN, plus datasheets (Plantower PMS5003, Bosch BME688,
  Semtech SX1262), Urbanski 2014 emission factors, Pasquill–Gifford
  dispersion coefficients, OSM/Overpass for Sibiri features.

## 20. Milestone (first deliverable)

Open the UI, see Sibiri, choose 10–100 sensors, hex/random/risk
placement, set wind and sensor sensitivity, run 10 000 Monte Carlo
scenarios, read P(detection), P(< 10/20/30 min), median latency, heatmap,
node positions, and find the run saved on disk.
