# Wildfire Sensor PoC

Low-cost autonomous wildfire early-detection research project focused on distributed ground nodes for Sardinia and Mediterranean environments.

## Current hypothesis
Start with the cheapest useful sensing PoC, validate it with real data, then add long-range radio, power autonomy and finally a custom PCB.

**PoC v0:** ESP32-S3 + Bosch BME688 + Plantower PMS5003.

## Repository

- `docs/multimodal-network-vision.md` — long-term fixed + mobile + UAV architecture
- `docs/multimodal-network-references.md` — research supporting the multimodal architecture
- `docs/sardinia-wildfire-baseline.md` — wildfire problem analysis for Sardinia
- `data/sardinia-wildfires.csv` — initial normalized dataset
- `docs/simulator-v1.md` — sensor network design simulator (Monte Carlo + web UI) for Sibiri
- more research / hardware notes will be added as the PoC evolves

## Network design simulator (V1)

[![ci](https://github.com/NicolaLisci/wildfire-sensor-poc/actions/workflows/ci.yml/badge.svg)](https://github.com/NicolaLisci/wildfire-sensor-poc/actions/workflows/ci.yml)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/NicolaLisci/wildfire-sensor-poc)

Interactive Monte Carlo simulator to size and place a wildfire sensor network anywhere in the world (default: Sibiri, Sardinia). Parametric models with declared provenance: results are comparative, not predictions.

```bash
make install && make ui-install && make ui-build
make run            # http://localhost:8000
```

Guide: [`docs/simulator-v1.md`](docs/simulator-v1.md) · design: [`docs/superpowers/specs/2026-09-27-simulator-v1-design.md`](docs/superpowers/specs/2026-09-27-simulator-v1-design.md)

Deploy: `render.yaml` + `Dockerfile`. Render deploys `main` after the CI checks pass. The public image caps a run at 20 000 scenarios; saved runs live in `/tmp` and disappear on restart, so download the run JSON to keep it.

## Design principles
1. Reuse validated academic hardware and algorithms where possible.
2. Validate sensing before radio and mechanics.
3. Avoid custom PCB until sensor selection is evidence-based.
4. Optimize later for cost, autonomy and deployment density.
5. Keep raw data: the dataset can become a core project asset.
6. Treat the PoC as research / decision support, not as a certified fire alarm.
