# Wildfire Sensor PoC — agent instructions

Research repository for a low-cost wildfire early-detection sensor network
(Sardinia). It holds the data baseline (`data/`, `docs/`) and the network
design simulator (`simulation/`, `ui/`). Chat with Nicola in Italian; code,
commits and documents are in English.

## Layout

| Path | What |
|---|---|
| `simulation/legacy_v0.py` | v0 Monte Carlo model, frozen, JSON config |
| `simulation/simulator.py` | CLI entry: `.json` config → v0, `.yaml` config → V1 |
| `simulation/config.py` | V1 config schema; every parameter is a `Param` with provenance |
| `simulation/core/` | models behind protocols: terrain, ignition, weather, fire, plume, sensors, radio, detection, monte_carlo, cost |
| `simulation/models/` | parameter sets for PMS5003, BME688, SX1262 with sources |
| `simulation/optimization/` | placement strategies and greedy optimiser |
| `simulation/api/` | FastAPI app, serves `ui/dist` when built |
| `simulation/configs/` | `sibiri_v0.json` (frozen), `sibiri_v1.yaml` (defaults) |
| `simulation/data/sibiri/` | local data with provenance README |
| `simulation/results/` | saved runs (git-ignored) |
| `ui/` | React + Vite + Leaflet UI |
| `docs/superpowers/specs/` | design specs — read the spec before touching a subsystem |
| `docs/superpowers/plans/` | implementation plans with checkboxes |
| `docs/adr/` | architecture decision records |
| `docs/data-sources.md` | registry of every external source; cite its IDs |

## Commands

```bash
make install      # uv venv + deps
make test         # pytest
make run          # API on :8000 (serves built UI)
make ui-install && make ui-build
make fetch-osm    # refresh simulation/data/sibiri/osm_features.geojson
cd ui && npm test -- --run          # UI unit tests (vitest, incl. i18n completeness)
cd ui && npm run build && npm run e2e   # Playwright end-to-end against FastAPI + built UI
python simulation/simulator.py --config simulation/configs/sibiri_v1.yaml --scenarios 1000
```

## Rules

1. Never invent sensor performance. Every parameter carries `provenance`
   in {measured, literature, assumed, simulated} and a `source`.
2. Assumptions live in config, never hard-coded in models.
3. Every run saves config, seed, `MODEL_VERSION`, git sha and results.
   Bump `MODEL_VERSION` in `simulation/__init__.py` when a model equation
   or default changes.
4. V1 results are comparative decision support, never predictions. Keep
   that notice in docs and UI.
5. v0 stays bit-identical: `tests/test_legacy_v0.py` pins its output.
6. Models are swapped through the protocols in `simulation/core/`; adapters
   for FARSITE/QUIC-Fire/WRF-SFIRE/HYSPLIT/ns-3 are stubs until real
   integration work is specced.
7. Workflow: spec (`docs/superpowers/specs`) → plan (`docs/superpowers/plans`)
   → TDD per task → commit per task. Record non-obvious decisions as ADRs.
8. Every fix leaves its test, seen failing first.
9. Data files added under `data/` or `simulation/data/` reference a
   `source_id` from `docs/data-sources.md`.
10. Every UI string goes through `t()`; `ui/src/i18n.test.ts` fails when an
    Italian translation is missing.
11. CI (`.github/workflows/ci.yml`) must be green before Railway deploys
    (`railway.json`, service set to wait for CI). Validate workflow edits
    with actionlint. The Railway CLI is linked to project
    `artistic-connection`; config-as-code is deprecated after 2026-12-01
    (`railway config migrate`).
