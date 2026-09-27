# Simulator V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A modular, reproducible Python simulator plus a local web UI to size and place a wildfire early-warning sensor network around Sibiri with Monte Carlo detection, LoRa delivery and cost metrics.

**Architecture:** Python package `simulation/` with protocol-based models (ignition, weather, fire, plume, sensors, radio) evaluated as NumPy arrays over scenarios × nodes × time steps, chunked Monte Carlo runner writing reproducible run records, greedy placement optimiser, FastAPI JSON API, React + Vite + Leaflet UI served by the same process.

**Tech Stack:** Python 3.11+, uv, numpy, scipy, pydantic v2, pyyaml, fastapi, uvicorn, pytest, httpx; Node 22, Vite, React 18, TypeScript, Leaflet, react-leaflet, vitest; GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-09-27-simulator-v1-design.md`

## Global Constraints

- Python ≥ 3.11, dependencies only those in `pyproject.toml` (numpy, scipy, pyyaml, fastapi, uvicorn, pydantic; dev: pytest, httpx).
- Every model parameter is a `Param(value, provenance, source, note)`; `provenance ∈ {measured, literature, assumed, simulated}`.
- Wind direction is meteorological: degrees the wind blows FROM, 0 = North, clockwise.
- Local frame: East-North metres centred on the study centre; `simulation/geo.py` is the only place converting lat/lon.
- Random numbers only from the `numpy.random.Generator` created from `config.seed`.
- Every Monte Carlo run writes `simulation/results/<run_id>/run.json` with config, seed, `MODEL_VERSION`, git sha, timestamp, results.
- v0 stays bit-identical: `python simulation/simulator.py --config simulation/configs/sibiri_v0.json` keeps working.
- Documentation and code in English; chat with Nicola in Italian.
- Commit after every task with a message ending in the `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>` line, then `git push origin main`.
- UI copy carries the notice "parametric model, simulated under declared assumptions, not a prediction".

## File map

| File | Responsibility |
|---|---|
| `simulation/__init__.py` | `MODEL_VERSION = "1.0.0"` |
| `simulation/legacy_v0.py` | v0 model, moved verbatim |
| `simulation/simulator.py` | CLI: JSON config → v0, YAML config → V1 |
| `simulation/config.py` | `Param`, section models, `SimConfig`, `load_config`, `resolve` |
| `simulation/geo.py` | `LocalFrame` lat/lon ↔ metres, disc sampling, grids |
| `simulation/core/terrain.py` | `StudyArea`, `RiskLayer`, OSM feature loader, synthetic fallback |
| `simulation/core/ignition.py` | `UniformIgnition`, `RiskBasedIgnition` |
| `simulation/core/weather.py` | `Weather`, `FixedWeather`, `MonteCarloWeather`, distributions |
| `simulation/core/scenario.py` | `ScenarioBatch` dataclass shared by all models |
| `simulation/core/fire.py` | `FireModel` protocol, `SimpleSpreadModel`, adapter stubs |
| `simulation/core/plume.py` | `SmokeModel` protocol, `ParametricPlumeModel`, `HysplitAdapter` |
| `simulation/core/sensors.py` | response chain, `NodeSensorModel`, fusion score |
| `simulation/core/radio.py` | `RadioModel` protocol, `SimpleLoRaLink`, `Ns3LoRaAdapter` |
| `simulation/core/detection.py` | `first_detection_time`, `ScenarioOutcome` |
| `simulation/core/monte_carlo.py` | `MonteCarloRunner`, metrics, heatmap, run record |
| `simulation/core/cost.py` | `CostModel` |
| `simulation/models/pms5003.py`, `bme688.py`, `sx1262.py` | parameter sets with provenance |
| `simulation/optimization/placement.py` | strategies + greedy optimiser |
| `simulation/optimization/objectives.py` | `p_detection_within`, constraint check |
| `simulation/api/server.py`, `schemas.py` | FastAPI app |
| `simulation/configs/sibiri_v1.yaml` | defaults |
| `simulation/data/sibiri/README.md`, `osm_features.geojson` | data + provenance |
| `scripts/fetch_osm_sibiri.py` | Overpass download |
| `tests/test_*.py` | one test module per source module |
| `ui/` | Vite app |
| `docs/simulator-v1.md`, `docs/adr/0001-parametric-v1.md`, `CLAUDE.md`, `AGENTS.md`, `Makefile`, `.github/workflows/ci.yml` | docs and tooling |

---

### Task 1: Repository scaffold and v0 preservation

**Files:**
- Create: `simulation/legacy_v0.py` (git mv of `simulation/simulator.py`), `simulation/__init__.py`, `simulation/simulator.py`, `simulation/results/.gitkeep`, `Makefile`, `CLAUDE.md`, `AGENTS.md` (symlink → CLAUDE.md), `.github/workflows/ci.yml`, `docs/adr/0001-parametric-v1.md`, `tests/__init__.py`, `tests/test_legacy_v0.py`
- Modify: `.gitignore` (already has results rule)

**Interfaces:**
- Produces: `simulation.legacy_v0.run(cfg) -> dict`, `simulation.legacy_v0.load_config(path)`; `simulation.MODEL_VERSION: str`; CLI `python simulation/simulator.py --config <json|yaml>`.

- [ ] **Step 1: Move v0 and write regression test**

```bash
git mv simulation/simulator.py simulation/legacy_v0.py
```

`tests/test_legacy_v0.py`:
```python
from simulation import legacy_v0

def test_v0_baseline_is_bit_identical():
    cfg = legacy_v0.load_config("simulation/configs/sibiri_v0.json")
    cfg.scenarios = 2000
    res = legacy_v0.run(cfg)
    # values pinned from the first run of this test; they must never drift
    assert res["sensor_count"] == 25
    assert res["detected_pct"] == PINNED_DETECTED
```
Run once with `print(res["detected_pct"], res["within_10_min_pct"])`, copy the numbers into `PINNED_DETECTED` / `PINNED_10`, and assert both.

- [ ] **Step 2: Run test, expect fail** (`ImportError: simulation` until `__init__.py` exists). Create `simulation/__init__.py` with `MODEL_VERSION = "1.0.0"`, run `pytest tests/test_legacy_v0.py -v`, expect PASS.

- [ ] **Step 3: Dispatching CLI** `simulation/simulator.py`:
```python
"""Entry point. JSON config -> legacy v0 model; YAML config -> V1."""
from __future__ import annotations
import argparse, sys
from pathlib import Path

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=False)
    args, rest = ap.parse_known_args(argv)
    if args.config and Path(args.config).suffix.lower() == ".json":
        from simulation import legacy_v0
        sys.argv = [sys.argv[0], "--config", args.config, *rest]
        return legacy_v0.main()
    from simulation.cli_v1 import main as v1_main   # created in Task 10
    return v1_main(["--config", args.config, *rest] if args.config else rest)

if __name__ == "__main__":
    main()
```
Until Task 10, `cli_v1` does not exist; the JSON path must work now: `python simulation/simulator.py --config simulation/configs/sibiri_v0.json --scenarios 100` prints JSON.

- [ ] **Step 4: Tooling files**

`Makefile`:
```make
.PHONY: install test ui-install ui-build run fetch-osm
install: ; uv venv .venv && uv pip install -e ".[dev]"
test: ; .venv/bin/pytest -q
ui-install: ; cd ui && npm ci
ui-build: ; cd ui && npm run build
run: ; .venv/bin/uvicorn simulation.api.server:app --reload --port 8000
fetch-osm: ; .venv/bin/python scripts/fetch_osm_sibiri.py
```

`.github/workflows/ci.yml`: ubuntu-latest, `astral-sh/setup-uv@v3`, `uv venv && uv pip install -e ".[dev]"`, `.venv/bin/pytest -q`; second job `actions/setup-node@v4` node 22, `cd ui && npm ci && npm run build && npm test -- --run` (the UI job is added in Task 12; add it now with `if: hashFiles('ui/package.json') != ''`).

`CLAUDE.md` (repo-level, English): purpose, layout table above, commands (`make install/test/run/ui-build`), rules copied from the spec §18 (provenance, reproducibility, v0 compatibility, no invented sensor performance), spec-driven workflow (spec in `docs/superpowers/specs`, plan in `docs/superpowers/plans`, ADR in `docs/adr`), commit convention. `AGENTS.md` → `ln -s CLAUDE.md AGENTS.md`.

`docs/adr/0001-parametric-v1.md`: context (need decision support before field data), decision (parametric Gaussian-shape plume, first-order sensor response, log-distance LoRa, greedy placement, behind protocols), alternatives rejected (FARSITE/HYSPLIT/ns-3 now: too heavy, no calibration data; analytic arrival-time model: loses sensor dynamics), consequences (numbers comparative only; MODEL_VERSION bump rule).

- [ ] **Step 5: Run `pytest -q`, commit** `chore: scaffold V1 repo, keep v0 as legacy baseline`, push.

---

### Task 2: Geometry and configuration schema

**Files:**
- Create: `simulation/geo.py`, `simulation/config.py`, `simulation/configs/sibiri_v1.yaml`, `tests/test_geo.py`, `tests/test_config.py`

**Interfaces:**
- Produces:
  - `LocalFrame(center_lat: float, center_lon: float)` with `to_xy(lat, lon) -> (x, y)` and `to_latlon(x, y) -> (lat, lon)` accepting floats or ndarrays.
  - `sample_disc(rng, n, radius) -> (x[n], y[n])`; `square_grid(radius, cell) -> (xs[k], ys[k], centers_x[c], centers_y[c])` (cell centres inside the disc).
  - `Param` pydantic model: `value: Any`, `provenance: Literal[...]`, `source: str = ""`, `note: str = ""`; `P(value, provenance, source="", note="")` helper.
  - `SimConfig` with sections `area, ignition, weather, fire, plume, sensors, radio, detection, monte_carlo, placement, cost, seed` (see YAML below). `load_config(path) -> SimConfig`, `SimConfig.from_dict(d)`, `SimConfig.resolved() -> dict` (values + provenance), `SimConfig.values() -> dict` (plain values).

- [ ] **Step 1: Failing tests**

`tests/test_geo.py`:
```python
import numpy as np
from simulation.geo import LocalFrame, sample_disc

def test_roundtrip_within_centimetres():
    f = LocalFrame(39.479912, 8.571033)
    lat, lon = f.to_latlon(500.0, -300.0)
    x, y = f.to_xy(lat, lon)
    assert abs(x - 500) < 0.01 and abs(y + 300) < 0.01

def test_sample_disc_inside_and_uniform():
    rng = np.random.default_rng(0)
    x, y = sample_disc(rng, 20000, 1000.0)
    r = np.hypot(x, y)
    assert r.max() <= 1000.0
    assert abs((r < 500).mean() - 0.25) < 0.02   # area ratio
```

`tests/test_config.py`:
```python
from simulation.config import load_config, SimConfig, Param

def test_default_yaml_loads_with_provenance():
    cfg = load_config("simulation/configs/sibiri_v1.yaml")
    assert cfg.area.radius_m.value == 1000
    assert cfg.fire.ef_pm25_g_per_kg.provenance == "literature"

def test_scalar_override_becomes_assumed_param():
    cfg = SimConfig.from_dict({"area": {"radius_m": 500}})
    assert cfg.area.radius_m == Param(value=500, provenance="assumed", source="config override")
    assert cfg.values()["area"]["radius_m"] == 500
```

- [ ] **Step 2: Run, expect ImportError.**

- [ ] **Step 3: Implement**

`simulation/geo.py`: `M_PER_DEG_LAT = 111_320.0`; `to_xy`: `x = (lon-center_lon)*M_PER_DEG_LAT*cos(radians(center_lat))`, `y = (lat-center_lat)*M_PER_DEG_LAT`; inverse likewise; `sample_disc`: `r = radius*sqrt(rng.random(n))`, `a = rng.random(n)*2π`; `square_grid`: `np.arange(-radius+cell/2, radius, cell)`, meshgrid, mask `hypot <= radius`.

`simulation/config.py`: `Param` as above; a `ParamField` validator (`field_validator("*", mode="before")` in a `Section(BaseModel)` base) that turns a non-dict value into `Param(value=v, provenance="assumed", source="config override")` while dict values validate as `Param`. Sections and defaults (value, provenance, source):

```
area: center_lat 39.479912 measured "brief", center_lon 8.571033 measured, radius_m 1000 assumed, heatmap_cell_m 50 assumed
ignition: model "uniform" assumed  (uniform|risk_based)
weather: model "fixed" assumed (fixed|monte_carlo); wind_dir_deg 270 assumed; wind_speed_ms 5 assumed; temperature_c 30 assumed; rh_pct 30 assumed;
         wind_dir_dist {"type":"uniform","low":0,"high":360} assumed; wind_speed_dist {"type":"uniform","low":1,"high":9} assumed;
         temperature_dist {"type":"normal","mu":30,"sigma":4} assumed; rh_dist {"type":"normal","mu":30,"sigma":10} assumed
fire: ros_ms 0.05 assumed; fuel_load_kg_m2 1.5 assumed; ef_pm25_g_per_kg 12 literature "Urbanski 2014, For. Ecol. Manage. 317:51-60, temperate forest 10-20 g/kg"; burn_time_s 600 assumed; max_area_m2 20000 assumed
plume: sigma_y_a 0.08 literature "Pasquill-Gifford class D (Turner 1970)"; sigma_y_b 0.9 literature; sigma_z_a 0.06 literature; sigma_z_b 0.85 literature; u_min_ms 0.5 assumed; calm_speed_ms 0.3 assumed; arrival_ramp_s 60 assumed; sigma_floor_m 5 assumed
sensors: node_type "fusion" assumed (pms5003|bme688|fusion); pms (from models/pms5003.py); bme (from models/bme688.py);
         fusion: w_pm 1.0 assumed, w_voc 0.5 assumed, w_trh 0.0 assumed, score_threshold 1.0 assumed, persistence_samples 2 assumed
radio: (from models/sx1262.py) + path_loss_exponent 2.9 assumed, shadowing_sigma_db 6 assumed, pl0_db 40 assumed "free space at 1 m, 868 MHz ≈ 31 dB + margin", d0_m 1, retries 3 assumed, spreading_factor 9 assumed, bandwidth_khz 125 assumed, gateway_lat/lon = centre
detection: dt_s 30 assumed, horizon_s 3600 assumed, target_minutes 10 assumed, thresholds_min [5,10,15,20,30] assumed, min_heatmap_samples 5 assumed, gap_threshold 0.5 assumed
monte_carlo: scenarios 10000 assumed, chunk_size 500 assumed
placement: strategy "hex" assumed, node_count 25 assumed, min_distance_m 60 assumed, manual_nodes [] , optimized {candidate_spacing_m 80, batch_scenarios 500, max_nodes 100, target_probability 0.9}
cost: (per-node EUR, all assumed "indicative 2026 retail"): mcu 8, pm_sensor 18, voc_sensor 12, lora 6, battery 10, solar 12, pcb 5, enclosure 15, installation 40
seed: 42 assumed
```
`sibiri_v1.yaml` writes every leaf as `{value, provenance, source}`; `load_config` reads YAML → `SimConfig.from_dict`. `resolved()` = `model_dump()`; `values()` strips to `.value` recursively.

- [ ] **Step 4: Run tests, expect PASS. Commit** `feat: geometry helpers and provenance-aware config schema`, push.

---

### Task 3: Study area, risk layer and OSM data

**Files:**
- Create: `simulation/core/__init__.py`, `simulation/core/terrain.py`, `scripts/fetch_osm_sibiri.py`, `simulation/data/sibiri/README.md`, `simulation/data/sibiri/osm_features.geojson` (fetched), `tests/test_terrain.py`

**Interfaces:**
- Produces: `StudyArea(center_lat, center_lon, radius_m)` with `.frame: LocalFrame`, `.contains(x, y) -> bool ndarray`, `.area_km2`; `RiskLayer.from_features(area, features: list[Feature], weights: dict, scales: dict, cell_m=25)` and `RiskLayer.synthetic(area, rng)`; `RiskLayer.sample(x, y) -> ndarray` (bilinear, normalised max 1), `.grid -> (xs, ys, values[ny,nx])`, `.provenance: str`; `load_osm_features(path) -> list[Feature]` where `Feature = (kind: Literal["road","building","agri"], xy: ndarray[k,2] in local metres)`; `build_risk_layer(area, cfg_values, data_dir) -> RiskLayer` (OSM file if present, else synthetic).

- [ ] **Step 1: Failing tests**
```python
import numpy as np
from simulation.core.terrain import StudyArea, RiskLayer

def test_risk_is_higher_near_a_road():
    area = StudyArea(39.479912, 8.571033, 1000)
    road = ("road", np.array([[-800.0, 0.0], [800.0, 0.0]]))
    layer = RiskLayer.from_features(area, [road], weights={"road": 1.0}, scales={"road": 150.0}, background=0.2)
    assert layer.sample(np.array([0.0]), np.array([10.0]))[0] > layer.sample(np.array([0.0]), np.array([600.0]))[0]
    assert layer.sample(np.array([0.0]), np.array([0.0]))[0] <= 1.0

def test_synthetic_fallback_declares_provenance():
    area = StudyArea(39.479912, 8.571033, 1000)
    layer = RiskLayer.synthetic(area, np.random.default_rng(0))
    assert layer.provenance == "assumed/synthetic"
```

- [ ] **Step 2: Run, expect fail.**

- [ ] **Step 3: Implement** `terrain.py`: raster on `square_grid(radius, cell_m)` covering the bounding square; for each feature densify polylines to points every `cell_m/2` m (buildings/polygons use their vertices + centroid), accumulate `weight * exp(-d²/(2 scale²))` using the minimum distance from each raster cell to the feature's points (`scipy.spatial.cKDTree.query`); add background; normalise to max 1. `synthetic`: two random "road" polylines through the disc and one cluster of 10 "building" points, seeded. `sample`: `scipy.ndimage.map_coordinates(order=1)`.

`scripts/fetch_osm_sibiri.py`: POST to `https://overpass-api.de/api/interpreter` with `User-Agent: wildfire-sensor-poc/1.0`, query highway/building/landuse ways `around:1500` of the centre, write GeoJSON FeatureCollection with `properties.kind` mapped (`highway→road`, `building→building`, `landuse in {farmland,farmyard,orchard,vineyard}→agri`) plus `properties.osm_id`, and a top-level `"provenance": {"source": "OpenStreetMap via Overpass API", "license": "ODbL", "fetched": ISO date}`. `load_osm_features` converts coordinates through `LocalFrame`.

`simulation/data/sibiri/README.md`: what each file is, licence, fetch command, date.

- [ ] **Step 4: Run `make fetch-osm`, tests PASS. Commit** `feat: study area, OSM-based risk layer with synthetic fallback`, push.

---

### Task 4: Scenario batch, ignition and weather

**Files:**
- Create: `simulation/core/scenario.py`, `simulation/core/ignition.py`, `simulation/core/weather.py`, `tests/test_ignition_weather.py`

**Interfaces:**
- Produces:
  - `ScenarioBatch(ix, iy, wind_dir_deg, wind_speed_ms, temperature_c, rh_pct)` all `ndarray[n]`; `.n`.
  - `IgnitionModel` protocol `sample(n, rng) -> (x, y)`; `UniformIgnition(area)`, `RiskBasedIgnition(area, risk_layer)` (rejection sampling, at most 50 rounds, falls back to uniform for remaining).
  - `WeatherModel` protocol `sample(n, rng) -> dict of 4 arrays`; `FixedWeather(dir, speed, t, rh)`, `MonteCarloWeather(dir_dist, speed_dist, t_dist, rh_dist)`; `draw(dist: dict, n, rng)` supports `uniform{low,high}`, `normal{mu,sigma}`, `lognormal{mu,sigma}`, `vonmises{mu_deg,kappa}` (degrees out), values clipped: speed ≥ 0, rh in [0,100].
  - `make_scenarios(cfg_values, area, risk_layer, n, rng) -> ScenarioBatch`.

- [ ] **Step 1: Failing tests**
```python
def test_risk_based_ignitions_follow_layer():  # more ignitions near the road than far
def test_fixed_weather_repeats_values():
def test_vonmises_draw_in_degrees_range():   # all in [0,360)
def test_same_seed_same_batch():
```
(Write bodies with the interfaces above; use the road layer from Task 3.)

- [ ] **Step 2–4: Run fail → implement → PASS → commit** `feat: ignition and weather models`, push.

---

### Task 5: Fire and plume models

**Files:**
- Create: `simulation/core/fire.py`, `simulation/core/plume.py`, `tests/test_fire_plume.py`

**Interfaces:**
- Produces:
  - `FireModel` protocol: `emission_rate(t: ndarray[k], batch: ScenarioBatch) -> ndarray[n,k]` µg/s PM2.5. `SimpleSpreadModel(ros_ms, fuel_load_kg_m2, ef_pm25_g_per_kg, burn_time_s, max_area_m2)`: `area = min(π(ros t)², max_area)`, `emission = area*fuel_load/burn_time*ef*1e6` (µg/s), broadcast to n. Stubs `FarsiteAdapter`, `QuicFireAdapter`, `WrfSfireAdapter` raise `NotImplementedError("FarsiteAdapter: not implemented in V1")`.
  - `SmokeModel` protocol: `concentration(batch, nodes_xy: ndarray[m,2], t: ndarray[k], fire: FireModel) -> ndarray[n,m,k]` µg/m³. `ParametricPlumeModel(params)`; `HysplitAdapter` stub.

- [ ] **Step 1: Failing tests**
```python
def test_emission_grows_then_caps():
def test_downwind_node_sees_more_than_crosswind_node():   # wind from 270 (west) blows toward east; node at (+300,0) > node at (0,300)
def test_concentration_zero_before_arrival():             # node 600 m downwind at 5 m/s: t_arr 120 s; conc at t=30 == 0
def test_concentration_decreases_with_distance():         # after arrival, 200 m > 600 m
def test_upwind_node_sees_only_diffusive_term():          # node at (-300,0): small but > 0 after enough time
def test_hysplit_adapter_not_implemented():
```

- [ ] **Step 2: Run, expect fail.**

- [ ] **Step 3: Implement plume**
```python
# wind vector (direction wind blows TO): theta = radians(dir_from + 180)
ux, uy = sin(theta), cos(theta)            # 0° = north, clockwise
dx = nodes_x[None,:] - ix[:,None]; dy = ...  # [n,m]
s = dx*ux + dy*uy                            # downwind distance
c = abs(-dx*uy + dy*ux)                      # crosswind
u_eff = max(speed, u_min)[:,None,None]
Q = fire.emission_rate(t, batch)[:,None,:]   # [n,1,k]
s_pos = clip(s, sigma_floor, None)[:,:,None]
sy = max(a_y*s_pos**b_y, sigma_floor); sz = ...
t_arr = s_pos/u_eff
ramp = clip((t[None,None,:]-t_arr)/arrival_ramp, 0, 1)
adv = where(s[:,:,None] > 0, Q/(pi*u_eff*sy*sz)*exp(-c[:,:,None]**2/(2*sy**2))*ramp, 0)
# diffusive term for calm / upwind: radial front at calm_speed, isotropic gaussian
r = hypot(dx,dy)[:,:,None]; sr = max(a_y*(calm_speed*t)**b_y, sigma_floor)  # [1,1,k]
ramp_d = clip((t - r/calm_speed)/arrival_ramp, 0, 1)
dif = Q/(pi*calm_speed*sr*sr)*exp(-r**2/(2*sr**2))*ramp_d
return adv + dif
```

- [ ] **Step 4: Tests PASS, commit** `feat: simple fire spread and parametric plume models`, push.

---

### Task 6: Sensor models and fusion

**Files:**
- Create: `simulation/models/__init__.py`, `simulation/models/pms5003.py`, `simulation/models/bme688.py`, `simulation/core/sensors.py`, `tests/test_sensors.py`

**Interfaces:**
- Produces:
  - `models/pms5003.py`: `PMS5003_DEFAULTS: dict[str, Param]` = `gain 1.0 assumed; noise_sigma_ug_m3 3.0 assumed "no outdoor characterisation yet"; tau_s 10 literature "Plantower PMS5003 datasheet: response ≤10 s"; sampling_interval_s 30 assumed; warmup_s 30 literature "datasheet"; background_ug_m3 8 assumed "typical rural PM2.5"; pm_threshold_ug_m3 25 assumed; pm1_ratio 0.7 assumed; pm10_ratio 1.3 assumed`.
  - `models/bme688.py`: `BME688_DEFAULTS` = `voc_per_pm 1.0 assumed "proxy: BME688 gas resistance does not identify smoke"; noise_sigma 5 assumed; tau_s 30 assumed; sampling_interval_s 30 assumed; warmup_s 300 literature "Bosch BME688 datasheet: gas sensor stabilisation"; background_voc 10 assumed; voc_threshold 30 assumed; t_gain_c_per_unit 0.0 assumed; t_threshold_c 2 assumed`.
  - `core/sensors.py`: `first_order_response(conc[n,m,k], dt, tau) -> [n,m,k]` (explicit Euler lag); `sample_and_hold(signal, t, interval) -> [n,m,k]`; `NodeSensorModel(node_type, pms: dict, bme: dict, fusion: dict)` with `readings(conc, t, rng) -> dict[str, ndarray]` (`pm25`, `pm1`, `pm10`, `voc`, `temp_anomaly`) and `anomaly_score(readings, t) -> [n,m,k]` (nan → 0 during warm-up).

- [ ] **Step 1: Failing tests**
```python
def test_first_order_lag_reaches_63pct_at_tau():
def test_warmup_masks_score():                 # score == 0 for t < warmup
def test_fusion_score_higher_than_pm_only_for_same_plume():
def test_noise_is_reproducible_with_seed():
```

- [ ] **Step 2–4: fail → implement → PASS → commit** `feat: PMS5003 and BME688 response models with fusion score`, push.

---

### Task 7: Radio model

**Files:**
- Create: `simulation/models/sx1262.py`, `simulation/core/radio.py`, `tests/test_radio.py`

**Interfaces:**
- Produces: `SX1262_DEFAULTS` = `tx_power_dbm 14 literature "ETSI EU868 limit; SX1262 up to 22 dBm"; antenna_gain_tx_dbi 2 assumed; antenna_gain_rx_dbi 3 assumed; sensitivity_dbm {7:-124, 8:-127, 9:-130, 10:-133, 11:-135, 12:-137} literature "Semtech SX1262 datasheet, BW 125 kHz"`. `RadioModel` protocol `delivery_probability(nodes_xy[m,2], gateway_xy[2]) -> [m]`; `SimpleLoRaLink(params)` with `.rssi(d)`, `.margin(d)`; `Ns3LoRaAdapter` stub.

- [ ] **Step 1: Failing tests** `test_pdr_monotone_decreasing_with_distance`, `test_pdr_near_one_at_100m`, `test_retries_increase_pdr`, `test_ns3_stub`.
- [ ] **Step 2–4: fail → implement (`PL = pl0 + 10 n log10(d/d0)`, `margin = tx+gt+gr-PL-sens[SF]`, `p1 = norm.cdf(margin/sigma)`, `pdr = 1-(1-p1)**retries`) → PASS → commit** `feat: simple LoRa link model with SX1262 parameters`, push.

---

### Task 8: Detection, Monte Carlo runner, cost

**Files:**
- Create: `simulation/core/detection.py`, `simulation/core/monte_carlo.py`, `simulation/core/cost.py`, `simulation/core/factory.py`, `tests/test_detection.py`, `tests/test_monte_carlo.py`, `tests/test_cost.py`

**Interfaces:**
- Produces:
  - `first_detection_time(score[n,m,k], t[k], threshold, persistence) -> det[n,m]` (inf when never).
  - `factory.build_models(cfg_values, area, risk_layer) -> Models(ignition, weather, fire, smoke, sensor, radio)`.
  - `MonteCarloRunner(cfg: SimConfig, nodes_xy[m,2], gateway_xy)` with `run(progress=None) -> RunResult`; `RunResult` dataclass: `metrics: dict` (`p_detection`, `p_within: {5:..,10:..}`, `p_alert`, `median_min`, `p90_min`, `n_scenarios`), `latencies_min: ndarray`, `detecting_node: ndarray[int]` (−1 none), `ignitions: (x, y)` (first 2000 kept for display), `heatmap: dict(xs, ys, p[ny,nx] with None, counts)`, `node_contribution: list[float]`, `coverage_gaps: list[[x,y]]`, `pdr_per_node: list[float]`, `cost: dict`.
  - `save_run(result, cfg, nodes_latlon, gateway_latlon, out_dir) -> run_id`; `load_run(run_id)`.
  - `CostModel(cost_values).summary(n_nodes, area_km2, protected_km2) -> dict(hardware_per_node, deployment_per_node, total, per_km2, per_protected_ha)`.

- [ ] **Step 1: Failing tests**
```python
def test_first_detection_requires_persistence():
def test_node_downwind_detects_and_upwind_does_not():   # fixed weather from 270, node at (+250,0) and (-800,0); ignition fixed at origin via manual batch
def test_same_seed_same_metrics():
def test_run_record_contains_provenance_and_version():
def test_cost_per_km2():
```

- [ ] **Step 2–4: implement runner:** loop over chunks; per chunk: `batch = make_scenarios(...)`, `conc = smoke.concentration(batch, nodes, t, fire)`, `readings = sensor.readings(conc, t, rng)`, `score = sensor.anomaly_score(readings, t)`, `det = first_detection_time(...)`; per scenario `t_first = det.min(1)`, `node = argmin`; `p_alert` uses `pdr[m]` and mask `det <= horizon`: `1 - prod(1 - pdr*mask)`. Heatmap: `np.digitize` ignitions into `heatmap_cell_m` bins, `p = mean(t_first <= target)` per bin, `None` under `min_heatmap_samples`. Run record JSON via `json.dumps(default=…)` with `git rev-parse --short HEAD` (fallback `"unknown"`). Commit `feat: detection engine, Monte Carlo runner, run records and cost model`, push.

---

### Task 9: Placement strategies and greedy optimiser

**Files:**
- Create: `simulation/optimization/__init__.py`, `simulation/optimization/placement.py`, `simulation/optimization/objectives.py`, `tests/test_placement.py`

**Interfaces:**
- Produces: `place(strategy, n, area, rng, risk_layer=None, manual_latlon=None, min_distance_m=60) -> ndarray[n,2]` for `hex|square|random|risk_based|manual`; `hex_lattice(radius, spacing) -> ndarray`, `fit_count(lattice_fn, radius, n) -> spacing` (bisection, 40 iterations); `optimize_greedy(cfg, area, risk_layer, gateway_xy, rng, progress=None) -> (nodes_xy, trace: list[dict(n, p_within_target)])`; `objectives.p_within(det_first[n], target_s) -> float`.

- [ ] **Step 1: Failing tests** `test_hex_returns_exact_count_inside_disc` (n in 10, 27, 100), `test_square_returns_exact_count`, `test_risk_based_respects_min_distance`, `test_manual_roundtrip`, `test_greedy_reaches_target_on_toy_case` (small radius 300 m, target 0.5, few candidates, ≤ 8 nodes).
- [ ] **Step 2–4: implement.** Greedy: candidates = `hex_lattice(radius, candidate_spacing)`; pre-sample batch of `batch_scenarios`; compute `det[n, n_cand]` once with the same pipeline as the runner (helper `detection_matrix(cfg, batch, nodes_xy)` in `monte_carlo.py`); loop: for each unchosen candidate compute `p = mean(min(det_current, det[:,c]) <= target)`, choose max; stop at `target_probability` or `max_nodes`. Commit `feat: placement strategies and greedy placement optimiser`, push.

---

### Task 10: V1 CLI and documentation

**Files:**
- Create: `simulation/cli_v1.py`, `docs/simulator-v1.md`, `tests/test_cli.py`
- Modify: `docs/data-sources.md` (append "Simulation sources" section with IDs from spec §19), `simulation/README.md` (add V1 section linking `docs/simulator-v1.md`), `README.md` (link)

**Interfaces:** `cli_v1.main(argv) -> int`; flags `--config`, `--scenarios`, `--nodes`, `--placement`, `--seed`, `--out simulation/results`; prints metrics JSON and the run id.

- [ ] **Step 1: Failing test** `test_cli_runs_small_config(tmp_path)` runs `main(["--config", "simulation/configs/sibiri_v1.yaml", "--scenarios", "200", "--out", str(tmp_path)])` and asserts a `run.json` exists with `model_version`.
- [ ] **Step 2–4: implement, write docs (how to run, meaning of every metric, provenance legend, caveats, how to swap a model), commit** `feat: V1 CLI, user guide and simulation source registry`, push.

---

### Task 11: FastAPI API

**Files:**
- Create: `simulation/api/__init__.py`, `simulation/api/schemas.py`, `simulation/api/server.py`, `tests/test_api.py`

**Interfaces:** endpoints of spec §14. Request bodies: `{"config": <partial config dict>, "nodes": [[lat,lon],...] | null, "gateway": [lat,lon] | null}` for placement/montecarlo/layers; `/api/simulate/single` adds `"ignition": [lat,lon]`, `"frame_every_s": 60`, `"grid_cell_m": 25` and returns `frames: [{t, conc: [[...]]}]`, `readings: {node_i: {t: [...], pm25: [...], voc: [...], score: [...]}}`, `node_states: [{node, alert_t}]`, `alert_time_s`; `/api/sensitivity` body `{"config":…, "nodes":…, "parameter": "sensors.pms.pm_threshold_ug_m3", "values": [10,25,50], "scenarios": 1000}` → `[{value, p_within_target, p_detection, median_min}]`; `/api/compare` body `{"configs": [{"name":…, "config":…, "nodes":…}], "scenarios": 2000}` → rows. Static: mount `ui/dist` at `/` when present. CORS allow `localhost:5173`.

- [ ] **Step 1: Failing tests** with `TestClient`: default config, placement hex count, montecarlo 200 scenarios returns metrics + run_id, single returns frames, sensitivity 3 values, compare 2 configs, risk layer grid, 501 for `plume.model: hysplit`, 400 for scenarios > 100000.
- [ ] **Step 2–4: implement, PASS, commit** `feat: FastAPI simulation API`, push.

---

### Task 12: UI scaffold, map, parameters, Monte Carlo results

**Files:**
- Create: `ui/` via `npm create vite@latest ui -- --template react-ts`; add `leaflet react-leaflet`, `@types/leaflet`, `vitest`; `ui/src/api.ts`, `ui/src/state.ts` (config + nodes + results, `useReducer`), `ui/src/components/MapView.tsx`, `ParametersPanel.tsx`, `ResultsPanel.tsx`, `HeatmapLayer.tsx` (Leaflet rectangles or canvas), `ui/src/geo.ts` (+ `geo.test.ts`), `ui/src/App.tsx`, `ui/vite.config.ts` proxy `/api` → `http://localhost:8000`.

**Interfaces:** `api.ts` typed functions mirroring Task 11; `state.ts` holds `config` (partial dict), `nodes: LatLon[]`, `gateway: LatLon`, `lastRun`.

- [ ] **Step 1: vitest** for `geo.ts` (`metresToLatLon` matches Python within 1e-6 deg for a known pair).
- [ ] **Step 2: Build UI**: layout per spec §15; map (OSM tiles, study circle with radius from config, draggable node markers, right-click removes, click on map in "add" mode adds, gateway marker), parameters panel (radius, node type, node count, placement, wind mode + values, PM/VOC thresholds, gain, target, scenario count select), RUN button (spinner, shows run id), results panel (metric tiles, latency histogram as SVG bars, node contribution list, gaps count), layer toggles (heatmap, risk, radio, ignitions). Header shows notice text. `npm run build` passes; add UI job to CI.
- [ ] **Step 3: Commit** `feat: web UI with map, parameters and Monte Carlo results`, push.

---

### Task 13: Single-scenario playback

**Files:** `ui/src/components/SingleScenario.tsx`, `PlumeLayer.tsx` (canvas `ImageOverlay` built from frame grid), `ReadingsChart.tsx` (SVG lines).

- [ ] Steps: click sets ignition (🔥 marker); Play/Pause/step with `setInterval`; marker colour: grey idle, orange when score > 0.5·threshold, red at alert; readings chart for the alerting node; alert time badge. Commit `feat: single-scenario playback with plume frames`, push.

---

### Task 14: Sensitivity and comparison tabs

**Files:** `ui/src/components/Sensitivity.tsx`, `Compare.tsx`.

- [ ] Sensitivity: parameter select (list from spec: pms gain, node count, wind speed, spacing via node count, PM threshold, VOC threshold, gateway position offset), min/max/steps, chart of P(det < target). Node-count sweeps call `/api/placement` per value. Compare: list of saved configurations (name + snapshot of state), "Add current", run → table (nodes, cost, coverage %, P det, P<10, median, p_alert). Commit `feat: sensitivity analysis and configuration comparison`, push.

---

### Task 15: End-to-end verification and handoff

- [ ] Run `pytest -q`, `npm run build`, start `make run`, open the UI, execute the first-deliverable checklist (spec §20) with 10 000 scenarios, take a screenshot into `docs/img/ui-v1.png`, verify a run directory exists.
- [ ] Update `README.md` (V1 section, screenshot, quick start), `simulation/README.md` (v0 vs V1), CI green.
- [ ] Capture the project note in the personal vault (outcome, status, next actions) and update `.remember`.
- [ ] Commit `docs: V1 quick start and verification`, push.
