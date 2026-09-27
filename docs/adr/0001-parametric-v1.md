# ADR 0001 — V1 uses declared parametric models behind swappable protocols

Date: 2026-09-27 · Status: accepted

## Context

We need to compare network densities, placements and sensor settings for
the Sibiri study area before any outdoor calibration data exist. Physical
tools (FARSITE/FlamMap, QUIC-Fire, WRF-SFIRE, HYSPLIT, ns-3 LoRaWAN) are
heavy to run, need inputs we do not have (fuel maps, meteorology fields)
and would give false precision on top of unknown sensor behaviour.

## Decision

V1 implements every stage as a light parametric model in NumPy, evaluated
on a scenarios × nodes × time-steps grid:

- Gaussian-shape anisotropic plume with power-law spread coefficients;
- circular fire growth driving emission strength;
- first-order sensor response with noise, warm-up and sampling;
- log-distance path loss with log-normal shadowing for LoRa;
- greedy placement on a candidate lattice.

Each stage sits behind a protocol (`FireModel`, `SmokeModel`,
`SensorModel`, `RadioModel`, `IgnitionModel`, `WeatherModel`) and adapter
classes for the physical tools exist as stubs so that the rest of the
simulator does not change when they are implemented.

## Alternatives rejected

- **Physical tools now**: no calibration data, heavy dependencies, slow
  Monte Carlo.
- **Analytic arrival-time model only** (no time grid): fast but cannot
  represent sensor lag, noise, persistence and fusion, which are exactly
  what the sensitivity analysis needs to explore.
- **Per-scenario Python loop**: too slow for 10 000+ scenarios behind a UI.

## Consequences

- Numbers are comparative only; docs and UI carry the notice.
- Every parameter has provenance; assumptions are visible and editable.
- `MODEL_VERSION` changes whenever an equation or default changes so that
  saved runs remain interpretable.
