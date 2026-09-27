# Sibiri simulation

> **V1 is here.** The modular simulator with web UI, provenance-tagged
> parameters and reproducible run records is documented in
> [`docs/simulator-v1.md`](../docs/simulator-v1.md). The v0 model below is
> kept frozen in `legacy_v0.py` as a baseline; `simulator.py` runs it when
> given the JSON config.

## v0 baseline

This folder contains a first-order Monte Carlo model for testing fixed sensor-network density around Sibiri.

Center:
- latitude: 39.479912
- longitude: 8.571033

## What the model does

For each simulated ignition it randomizes:
- ignition point inside a circular study area;
- wind direction;
- wind speed.

Each sensor receives a simplified anisotropic smoke-plume signal. Detection depends on:
- distance;
- whether the sensor is downwind;
- plume width;
- wind speed;
- assumed base sensor reach;
- detection threshold;
- sensor response delay.

The model then reports the share of simulated ignitions detected within 5, 10, 20, 30 and 60 minutes.

## Important limitation

This is **not a physical wildfire or CFD model** and its current percentages are not predictions of real-world performance.

The model is designed to compare layouts and expose which assumptions matter most before field calibration.

The most uncertain parameter is currently the real outdoor response of the BME688 + PMS5003 node.

## Run

```bash
python simulation/simulator.py \
  --config simulation/configs/sibiri_v0.json
```

Compare sensor counts:

```bash
python simulation/simulator.py --config simulation/configs/sibiri_v0.json --sensors 40
```

Compare placement strategies:

```bash
python simulation/simulator.py --config simulation/configs/sibiri_v0.json --placement risk
```

## Baseline result

With the current deliberately conservative assumptions:

- study radius: 1 km
- study area: ~3.14 km²
- 25 fixed nodes
- 10,000 Monte Carlo ignitions
- assumed base sensing reach: 100 m

the v0 model produced approximately:

- 27.2% detected within 60 min
- 17.6% detected within 10 min
- median detection time among detected events: ~9.1 min

A density sweep under the same assumptions produced approximately:

| nodes | detected | detected <10 min |
|---:|---:|---:|
| 10 | 10.9% | 6.9% |
| 20 | 21.8% | 14.1% |
| 30 | 32.3% | 20.6% |
| 40 | 40.9% | 26.8% |
| 60 | 56.2% | 38.8% |

These numbers are useful **only comparatively** until the smoke-response model is calibrated in the field.

## Next versions

v1:
- real DEM / terrain
- land-cover / fuel classes
- prevailing wind distributions
- historical ignition-risk surface
- road / human activity weighting

v2:
- calibrate smoke detection from outdoor experiments
- derive probability-of-detection curves
- optimize sensor placement for target detection time

v3:
- integrate FARSITE / FlamMap / HYSPLIT where useful
- add LoRa link-budget / terrain visibility model
