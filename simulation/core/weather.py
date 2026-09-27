"""Weather models. Future: ERA5-derived climatology per season / hour."""
from __future__ import annotations

from typing import Protocol

import numpy as np


class WeatherModel(Protocol):
    def sample(self, n: int, rng: np.random.Generator) -> dict[str, np.ndarray]: ...


def draw(dist: dict, n: int, rng: np.random.Generator) -> np.ndarray:
    t = dist.get("type")
    if t == "uniform":
        return rng.uniform(float(dist["low"]), float(dist["high"]), n)
    if t == "normal":
        return rng.normal(float(dist["mu"]), float(dist["sigma"]), n)
    if t == "lognormal":
        return rng.lognormal(float(dist["mu"]), float(dist["sigma"]), n)
    if t == "vonmises":
        mu = np.radians(float(dist["mu_deg"]))
        return np.degrees(rng.vonmises(mu, float(dist["kappa"]), n)) % 360.0
    if t == "constant":
        return np.full(n, float(dist["value"]))
    raise ValueError(f"unknown distribution type: {t}")


class FixedWeather:
    def __init__(self, wind_dir_deg: float, wind_speed_ms: float, temperature_c: float, rh_pct: float):
        self.v = dict(wind_dir_deg=wind_dir_deg, wind_speed_ms=wind_speed_ms, temperature_c=temperature_c, rh_pct=rh_pct)

    def sample(self, n, rng):
        return {k: np.full(n, float(v)) for k, v in self.v.items()}


class MonteCarloWeather:
    def __init__(self, wind_dir_dist: dict, wind_speed_dist: dict, temperature_dist: dict, rh_dist: dict):
        self.d = dict(wind_dir_deg=wind_dir_dist, wind_speed_ms=wind_speed_dist, temperature_c=temperature_dist, rh_pct=rh_dist)

    def sample(self, n, rng):
        out = {k: draw(d, n, rng) for k, d in self.d.items()}
        out["wind_dir_deg"] = out["wind_dir_deg"] % 360.0
        out["wind_speed_ms"] = np.clip(out["wind_speed_ms"], 0.0, None)
        out["rh_pct"] = np.clip(out["rh_pct"], 0.0, 100.0)
        return out


def build_weather(cfg_values: dict) -> WeatherModel:
    w = cfg_values["weather"]
    if w["model"] == "era5":
        from simulation.core.era5 import Era5Weather, find_climatology, load_table

        a = cfg_values["area"]
        meta = find_climatology(float(a["center_lat"]), float(a["center_lon"]))
        if meta is None:
            raise ValueError("no ERA5 climatology within 15 km of the study centre; prepare one with scripts/fetch_era5_climatology.py")
        return Era5Weather(load_table(meta["table"]), w["era5_months"], w["era5_hours"])
    if w["model"] == "fixed":
        return FixedWeather(w["wind_dir_deg"], w["wind_speed_ms"], w["temperature_c"], w["rh_pct"])
    if w["model"] == "monte_carlo":
        return MonteCarloWeather(w["wind_dir_dist"], w["wind_speed_dist"], w["temperature_dist"], w["rh_dist"])
    raise ValueError(f"unknown weather model: {w['model']}")
