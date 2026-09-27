"""Plantower PMS5003 particulate sensor parameters.

Datasheet values are literature-derived (Plantower PMS5003 datasheet,
rev. 2016: resolution 1 µg/m³, response time ≤ 10 s, stable output after
30 s). Outdoor smoke sensitivity is NOT characterised yet: gain, noise and
threshold are assumptions to be replaced by field measurements.
"""
from simulation.provenance import P

DATASHEET = "Plantower PMS5003 datasheet (2016)"

PMS5003_DEFAULTS = {
    "gain": P(1.0, "assumed", "no outdoor smoke calibration yet; unity gain on plume PM2.5"),
    "noise_sigma_ug_m3": P(3.0, "assumed", "no outdoor characterisation; indicative short-term noise"),
    "tau_s": P(10.0, "literature", f"{DATASHEET}: total response time <= 10 s"),
    "sampling_interval_s": P(30.0, "assumed", "firmware sampling period chosen for battery budget"),
    "warmup_s": P(30.0, "literature", f"{DATASHEET}: stable data after 30 s from power-on"),
    "background_ug_m3": P(8.0, "assumed", "typical rural Mediterranean PM2.5 background"),
    "pm_threshold_ug_m3": P(25.0, "assumed", "anomaly threshold above background; sweep in sensitivity analysis"),
    "pm1_ratio": P(0.7, "assumed", "PM1/PM2.5 ratio for biomass smoke, indicative"),
    "pm10_ratio": P(1.3, "assumed", "PM10/PM2.5 ratio for biomass smoke, indicative"),
}
