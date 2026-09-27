"""V1 configuration schema.

Every leaf parameter is a :class:`Param` carrying its value and provenance
(spec §18). YAML / JSON / API input may give either a plain scalar (then
recorded as ``assumed`` with source ``config override``) or a mapping
``{value, provenance, source, note}``.
"""
from __future__ import annotations

from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, field_validator

from simulation.models.bme688 import BME688_DEFAULTS
from simulation.models.pms5003 import PMS5003_DEFAULTS
from simulation.models.sx1262 import SX1262_DEFAULTS
from simulation.provenance import P, Param, Provenance  # noqa: F401  (re-exported)


class Section(BaseModel):
    """Base for config sections: scalars are wrapped into assumed Params."""

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def _wrap(cls, v, info):
        field = cls.model_fields[info.field_name]
        if isinstance(v, (Param, Section)):
            return v
        if isinstance(v, dict):
            ann = field.annotation
            if isinstance(ann, type) and issubclass(ann, Section):
                return v
            if "value" in v and "provenance" in v:
                return v
            if "value" in v:
                return {**v, "provenance": "assumed", "source": v.get("source", "config override")}
            return Param(value=v, provenance="assumed", source="config override")
        return Param(value=v, provenance="assumed", source="config override")


def _values(obj: Any) -> Any:
    if isinstance(obj, Param):
        return obj.value
    if isinstance(obj, Section):
        return {k: _values(getattr(obj, k)) for k in type(obj).model_fields}
    return obj


class Area(Section):
    name: Param = P("Sibiri, Sardinia", "measured", "project brief")
    center_lat: Param = P(39.479912, "measured", "project brief: Sibiri study centre")
    center_lon: Param = P(8.571033, "measured", "project brief: Sibiri study centre")
    radius_m: Param = P(1000.0, "assumed", "default study radius from the brief")
    heatmap_cell_m: Param = P(50.0, "assumed", "heatmap resolution")
    risk_cell_m: Param = P(25.0, "assumed", "risk raster resolution")


class RiskWeights(Section):
    fire: Param = P(0.5, "assumed", "kernel weight around past burnt areas (EFFIS)")
    road: Param = P(1.0, "assumed", "ignition risk kernel weight near roads/tracks")
    building: Param = P(1.0, "assumed", "kernel weight near buildings / human activity")
    agri: Param = P(0.5, "assumed", "kernel weight in agricultural land")
    background: Param = P(0.2, "assumed", "uniform background risk")


class RiskScales(Section):
    fire: Param = P(2000.0, "assumed", "kernel length scale around past burnt areas, metres")
    road: Param = P(150.0, "assumed", "kernel length scale, metres")
    building: Param = P(150.0, "assumed", "kernel length scale, metres")
    agri: Param = P(200.0, "assumed", "kernel length scale, metres")


class Ignition(Section):
    model: Param = P("uniform", "assumed", "uniform | risk_based")
    fire_history: Param = P(False, "assumed", "add EFFIS burnt areas to the risk layer (kernel)")
    risk_weights: RiskWeights = RiskWeights()
    risk_scales: RiskScales = RiskScales()


class Weather(Section):
    model: Param = P("fixed", "assumed", "fixed | monte_carlo | era5 (local ERA5-Land climatology)")
    era5_months: Param = P([6, 7, 8, 9], "assumed", "fire season months sampled from the ERA5 climatology")
    era5_hours: Param = P(list(range(10, 21)), "assumed", "hours of day sampled (local ignitions are mostly daytime); UTC in ERA5")
    wind_dir_deg: Param = P(270.0, "assumed", "direction the wind blows FROM, meteorological")
    wind_speed_ms: Param = P(5.0, "assumed", "")
    temperature_c: Param = P(30.0, "assumed", "")
    rh_pct: Param = P(30.0, "assumed", "")
    wind_dir_dist: Param = P({"type": "uniform", "low": 0.0, "high": 360.0}, "assumed", "no ERA5 climatology yet")
    wind_speed_dist: Param = P({"type": "uniform", "low": 1.0, "high": 9.0}, "assumed", "same range as v0")
    temperature_dist: Param = P({"type": "normal", "mu": 30.0, "sigma": 4.0}, "assumed", "summer daytime")
    rh_dist: Param = P({"type": "normal", "mu": 30.0, "sigma": 10.0}, "assumed", "summer daytime")


class Fire(Section):
    model: Param = P("simple_spread", "assumed", "simple_spread | farsite | quicfire | wrf_sfire")
    ros_ms: Param = P(0.05, "assumed", "rate of spread, order of magnitude for Mediterranean shrub in low wind")
    fuel_load_kg_m2: Param = P(1.5, "assumed", "fine fuel load")
    ef_pm25_g_per_kg: Param = P(12.0, "literature", "Urbanski 2014, For. Ecol. Manage. 317:51-60, temperate forest PM2.5 EF 10-20 g/kg")
    burn_time_s: Param = P(600.0, "assumed", "residence time of the flaming front")
    max_area_m2: Param = P(20000.0, "assumed", "cap: early-detection horizon, 2 ha")
    fuel_model: Param = P("uniform", "assumed", "uniform | landcover (ESA WorldCover classes set spread and burnable land)")
    fuel_ros_factor: Param = P({"grassland": 1.6, "shrubland": 1.2, "tree_cover": 0.6, "cropland": 1.0, "herbaceous_wetland": 0.8, "mangroves": 0.4,
                                "built_up": 0.0, "bare": 0.0, "water": 0.0, "snow_ice": 0.0, "moss_lichen": 0.0}, "assumed",
                               "relative surface-fire spread by land-cover class; 0 = not burnable; indicative, to be replaced by local fuel data")
    slope_effect: Param = P(False, "assumed", "multiply spread by the FBP slope factor at the ignition (needs the DEM)")


class Plume(Section):
    model: Param = P("parametric", "assumed", "parametric | hysplit")
    sigma_y_a: Param = P(0.08, "literature", "Briggs (1973) rural dispersion, class D: sigma = a x (1 + b x)^-1/2; as tabulated in Hanna, Briggs & Hosker (1982), Handbook on Atmospheric Diffusion")
    sigma_y_b: Param = P(0.0001, "literature", "Briggs (1973) rural dispersion, class D: sigma = a x (1 + b x)^-1/2; as tabulated in Hanna, Briggs & Hosker (1982), Handbook on Atmospheric Diffusion")
    sigma_z_a: Param = P(0.06, "literature", "Briggs (1973) rural dispersion, class D: sigma = a x (1 + b x)^-1/2; as tabulated in Hanna, Briggs & Hosker (1982), Handbook on Atmospheric Diffusion")
    sigma_z_b: Param = P(0.0015, "literature", "Briggs (1973) rural dispersion, class D: sigma = a x (1 + b x)^-1/2; as tabulated in Hanna, Briggs & Hosker (1982), Handbook on Atmospheric Diffusion")
    u_min_ms: Param = P(0.5, "assumed", "floor on advection speed")
    calm_speed_ms: Param = P(0.3, "assumed", "isotropic diffusive front speed for calm / upwind")
    arrival_ramp_s: Param = P(60.0, "assumed", "linear rise after arrival")
    sigma_floor_m: Param = P(5.0, "assumed", "minimum plume width")
    ground_fraction: Param = P(0.02, "assumed", "share of emitted PM2.5 that stays in the near-ground layer; stands in for plume rise; main calibration knob")
    calm_transition_ms: Param = P(1.0, "assumed", "below this wind speed the advective plume fades out")
    mixing_height_m: Param = P(50.0, "assumed", "vertical dilution depth of the calm-wind diffusive puff")
    windy_diffusive_share: Param = P(0.05, "assumed", "share of the diffusive puff kept when wind is above calm_transition_ms")


class Fusion(Section):
    w_pm: Param = P(1.0, "assumed", "weight of PM anomaly")
    w_voc: Param = P(0.5, "assumed", "weight of VOC anomaly")
    w_trh: Param = P(0.0, "assumed", "weight of T/RH anomaly; disabled in V1")
    score_threshold: Param = P(1.0, "assumed", "anomaly score at which a node alerts")
    persistence_samples: Param = P(2, "assumed", "consecutive samples above threshold")


class PMS(Section):
    gain: Param = PMS5003_DEFAULTS["gain"]
    noise_sigma_ug_m3: Param = PMS5003_DEFAULTS["noise_sigma_ug_m3"]
    tau_s: Param = PMS5003_DEFAULTS["tau_s"]
    sampling_interval_s: Param = PMS5003_DEFAULTS["sampling_interval_s"]
    warmup_s: Param = PMS5003_DEFAULTS["warmup_s"]
    background_ug_m3: Param = PMS5003_DEFAULTS["background_ug_m3"]
    background_source: Param = P("assumed", "assumed", "assumed | cams (fire-season median of CAMS EAC4 PM2.5 at the study area)")
    pm_threshold_ug_m3: Param = PMS5003_DEFAULTS["pm_threshold_ug_m3"]
    pm1_ratio: Param = PMS5003_DEFAULTS["pm1_ratio"]
    pm10_ratio: Param = PMS5003_DEFAULTS["pm10_ratio"]



class BME(Section):
    voc_per_pm: Param = BME688_DEFAULTS["voc_per_pm"]
    noise_sigma: Param = BME688_DEFAULTS["noise_sigma"]
    tau_s: Param = BME688_DEFAULTS["tau_s"]
    sampling_interval_s: Param = BME688_DEFAULTS["sampling_interval_s"]
    warmup_s: Param = BME688_DEFAULTS["warmup_s"]
    background_voc: Param = BME688_DEFAULTS["background_voc"]
    voc_threshold: Param = BME688_DEFAULTS["voc_threshold"]
    t_gain_c_per_unit: Param = BME688_DEFAULTS["t_gain_c_per_unit"]
    t_threshold_c: Param = BME688_DEFAULTS["t_threshold_c"]



class Sensors(Section):
    node_type: Param = P("fusion", "assumed", "pms5003 | bme688 | fusion")
    cold_start: Param = P(False, "assumed", "nodes already running at ignition; true = power on at t=0 and apply warm-up")
    pms: PMS = PMS()
    bme: BME = BME()
    fusion: Fusion = Fusion()


class Radio(Section):
    model: Param = P("simple_lora", "assumed", "simple_lora | terrain_lora (Copernicus DEM diffraction) | ns3")
    node_antenna_m: Param = P(2.0, "assumed", "node antenna height above ground")
    gateway_antenna_m: Param = P(6.0, "assumed", "gateway antenna height above ground")
    frequency_mhz: Param = P(868.0, "literature", "EU868 band")
    tx_power_dbm: Param = SX1262_DEFAULTS["tx_power_dbm"]
    antenna_gain_tx_dbi: Param = SX1262_DEFAULTS["antenna_gain_tx_dbi"]
    antenna_gain_rx_dbi: Param = SX1262_DEFAULTS["antenna_gain_rx_dbi"]
    sensitivity_dbm: Param = SX1262_DEFAULTS["sensitivity_dbm"]
    spreading_factor: Param = P(9, "assumed", "SF9 as a range/airtime compromise")
    bandwidth_khz: Param = P(125, "assumed", "")
    path_loss_exponent: Param = P(2.9, "assumed", "rural terrain with vegetation, indicative")
    shadowing_sigma_db: Param = P(6.0, "assumed", "log-normal shadowing")
    pl0_db: Param = P(40.0, "assumed", "path loss at d0 = 1 m at 868 MHz: free space 31 dB plus mismatch margin")
    d0_m: Param = P(1.0, "assumed", "reference distance")
    retries: Param = P(3, "assumed", "uplink attempts per alert")
    gateway_lat: Param = P(None, "assumed", "null = gateway at the study centre")
    gateway_lon: Param = P(None, "assumed", "null = gateway at the study centre")


class Detection(Section):
    dt_s: Param = P(30.0, "assumed", "time step of the simulation grid")
    horizon_s: Param = P(3600.0, "assumed", "simulated duration per scenario")
    target_minutes: Param = P(10.0, "assumed", "detection latency target")
    thresholds_min: Param = P([5, 10, 15, 20, 30], "assumed", "reported latency thresholds")
    min_heatmap_samples: Param = P(5, "assumed", "cells with fewer ignitions are left empty")
    gap_threshold: Param = P(0.5, "assumed", "cells below this P(detection<target) are coverage gaps")


class MonteCarlo(Section):
    mode: Param = P("fixed", "assumed", "fixed | adaptive (stop when the CI of the end-to-end alert metric is narrow enough)")
    scenarios: Param = P(10000, "assumed", "scenario count in fixed mode")
    min_scenarios: Param = P(500, "assumed", "adaptive: first stage; stages double")
    max_scenarios: Param = P(20000, "assumed", "adaptive: hard cap")
    target_half_width: Param = P(0.02, "assumed", "adaptive: stop when the CI half-width is at or below this")
    chunk_size: Param = P(500, "assumed", "scenarios per NumPy chunk")
    keep_ignitions: Param = P(2000, "assumed", "ignition points kept for display")
    confidence: Param = P(0.95, "assumed", "confidence level of reported intervals")


class Optimized(Section):
    candidate_spacing_m: Param = P(80.0, "assumed", "candidate lattice spacing (grows for large areas, see max_candidates)")
    max_candidates: Param = P(600, "assumed", "cap on candidate positions; keeps the optimiser cost bounded")
    batch_scenarios: Param = P(2000, "assumed", "training scenarios used to score candidates")
    validation_scenarios: Param = P(2000, "assumed", "independent scenarios used for the stopping rule")
    max_nodes: Param = P(100, "assumed", "")
    target_probability: Param = P(0.9, "assumed", "P(detection < target) constraint")


class Placement(Section):
    strategy: Param = P("hex", "assumed", "hex | square | random | risk_based | manual | optimized")
    node_count: Param = P(25, "assumed", "")
    min_distance_m: Param = P(60.0, "assumed", "minimum spacing for risk_based placement")
    manual_nodes: Param = P([], "assumed", "list of [lat, lon]")
    optimized: Optimized = Optimized()


class Cost(Section):
    mcu_eur: Param = P(8.0, "assumed", "indicative 2026 retail, ESP32-S3 module")
    pm_sensor_eur: Param = P(18.0, "assumed", "indicative 2026 retail, PMS5003")
    voc_sensor_eur: Param = P(12.0, "assumed", "indicative 2026 retail, BME688")
    lora_eur: Param = P(6.0, "assumed", "indicative 2026 retail, SX1262 module")
    battery_eur: Param = P(10.0, "assumed", "indicative, Li-ion cell + protection")
    solar_eur: Param = P(12.0, "assumed", "indicative, small panel + charger")
    pcb_eur: Param = P(5.0, "assumed", "indicative, small batch")
    enclosure_eur: Param = P(15.0, "assumed", "indicative, IP65 box + mounting")
    installation_eur: Param = P(0.0, "assumed", "decision by Nicola, 2026-09-27: installation done in-house, labour not costed")
    gateway_eur: Param = P(250.0, "assumed", "indicative outdoor LoRa gateway")


class Uncertainty(Section):
    ranges: Param = P({
        "plume.ground_fraction": {"low": 0.005, "high": 0.05},
        "sensors.pms.gain": {"low": 0.5, "high": 1.5},
        "sensors.pms.pm_threshold_ug_m3": {"low": 15.0, "high": 50.0},
        "sensors.bme.voc_threshold": {"low": 15.0, "high": 60.0},
        "fire.ros_ms": {"low": 0.02, "high": 0.12},
        "radio.path_loss_exponent": {"low": 2.5, "high": 3.5},
        "radio.shadowing_sigma_db": {"low": 4.0, "high": 10.0},
    }, "assumed", "plausible ranges of the key assumptions, used by tornado and robustness analyses")


class SimConfig(Section):
    area: Area = Area()
    ignition: Ignition = Ignition()
    weather: Weather = Weather()
    fire: Fire = Fire()
    plume: Plume = Plume()
    sensors: Sensors = Sensors()
    radio: Radio = Radio()
    detection: Detection = Detection()
    monte_carlo: MonteCarlo = MonteCarlo()
    placement: Placement = Placement()
    cost: Cost = Cost()
    uncertainty: Uncertainty = Uncertainty()
    seed: Param = P(42, "assumed", "random seed")

    @classmethod
    def from_dict(cls, d: dict | None) -> "SimConfig":
        return cls.model_validate(_deep_merge(_defaults_dict(), d or {}))

    def resolved(self) -> dict:
        return self.model_dump()

    def values(self) -> dict:
        return _values(self)


def _defaults_dict() -> dict:
    return SimConfig().model_dump()


def _deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict) and not ("value" in out[k] and "provenance" in out[k]):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: str) -> SimConfig:
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return SimConfig.from_dict(data)


def dump_default_yaml(path: str) -> None:
    cfg = SimConfig.from_dict({})
    header = (
        "# Sibiri V1 default configuration.\n"
        "# Every leaf is {value, provenance, source}. provenance in\n"
        "# {measured, literature, assumed, simulated}. A plain scalar is\n"
        "# accepted and recorded as 'assumed' (source: config override).\n"
        "# Generated by: python -m simulation.config --dump\n"
    )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(header)
        yaml.safe_dump(cfg.resolved(), fh, sort_keys=False, allow_unicode=True)


if __name__ == "__main__":
    import sys

    if "--dump" in sys.argv:
        dump_default_yaml("simulation/configs/sibiri_v1.yaml")
        print("written simulation/configs/sibiri_v1.yaml")
