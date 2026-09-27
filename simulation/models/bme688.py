"""Bosch BME688 gas / T / RH / P sensor parameters.

The BME688 gas resistance responds to a broad range of VOCs and does not
identify smoke. V1 treats its output as a proportional proxy of plume
PM2.5 (assumed) so that it can act as a complementary signal in fusion.
Temperature and humidity anomaly terms exist with zero weight by default.
"""
from simulation.provenance import P

DATASHEET = "Bosch BME688 datasheet (2021)"

BME688_DEFAULTS = {
    "voc_per_pm": P(1.0, "assumed", "proxy: VOC index units per µg/m³ of plume PM2.5; sensor does not identify smoke"),
    "noise_sigma": P(5.0, "assumed", "indicative VOC proxy noise"),
    "tau_s": P(30.0, "assumed", "gas sensor thermal cycle response, indicative"),
    "sampling_interval_s": P(30.0, "assumed", "firmware sampling period"),
    "warmup_s": P(300.0, "literature", f"{DATASHEET}: gas sensor needs several minutes of stabilisation"),
    "background_voc": P(10.0, "assumed", "baseline VOC proxy level"),
    "voc_threshold": P(30.0, "assumed", "anomaly threshold; sweep in sensitivity analysis"),
    "t_gain_c_per_unit": P(0.0, "assumed", "temperature anomaly per unit of normalised plume; disabled in V1"),
    "t_threshold_c": P(2.0, "assumed", "temperature anomaly threshold"),
}
